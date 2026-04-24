from __future__ import annotations

import asyncio
import copy
import json
import logging
import re
from datetime import datetime, timedelta, timezone
from itertools import combinations
from random import SystemRandom
from typing import Optional, List, Dict, Any

import httpx
from sqlalchemy import delete, select, update, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.engine.card import Card, evaluate_hand, HAND_RANK_NAMES
from app.models.game import Game, GamePlayer, GameAction, GameResult
from app.models.room import Room, RoomPlayer
from app.models.ai_character import AICharacter
from app.services.settlement_repair import rebuild_ai_character_stats
from app.models.user import User
from app.schemas.game import GamePlayerState, GameStateResponse
from app.services.ai_catalog import material_avatar_url
from app.ws.manager import manager

_GAME_AI_LOCKS: dict[int, asyncio.Lock] = {}
_GAME_TIMEOUT_TASKS: dict[int, asyncio.Task] = {}
logger = logging.getLogger(__name__)
DEFAULT_ACTION_TIMEOUT_SECONDS = 20


class GameService:
    """Service for game operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def _utc_now() -> datetime:
        return datetime.now(timezone.utc)

    @staticmethod
    def _build_deck() -> List[str]:
        suits = ["s", "h", "d", "c"]
        ranks = ["A", "K", "Q", "J", "T", "9", "8", "7", "6", "5", "4", "3", "2"]
        return [f"{rank}{suit}" for suit in suits for rank in ranks]

    @staticmethod
    def _build_shuffled_deck() -> List[str]:
        deck = GameService._build_deck()
        SystemRandom().shuffle(deck)
        return deck

    @staticmethod
    def _seat_after(seats: List[int], current_seat: int) -> int:
        higher = [seat for seat in seats if seat > current_seat]
        return higher[0] if higher else seats[0]

    @staticmethod
    def _ordered_from(seats: List[int], start_seat: int) -> List[int]:
        if start_seat not in seats:
            return seats[:]
        idx = seats.index(start_seat)
        return seats[idx:] + seats[:idx]

    @staticmethod
    def _is_player_available(player: dict) -> bool:
        return not player["is_folded"]

    @staticmethod
    def _can_player_act(player: dict) -> bool:
        return not player["is_folded"] and not player["is_all_in"] and player["stack"] > 0

    @staticmethod
    def _card_objects(card_codes: List[str]) -> List[Card]:
        return [Card.from_string(code) for code in card_codes]

    @staticmethod
    def _compare_scores(a: tuple[int, List[int]], b: tuple[int, List[int]]) -> int:
        if a[0] != b[0]:
            return -1 if a[0] < b[0] else 1

        for i in range(max(len(a[1]), len(b[1]))):
            left = a[1][i] if i < len(a[1]) else -1
            right = b[1][i] if i < len(b[1]) else -1
            if left != right:
                return -1 if left < right else 1
        return 0

    async def create_game(self, room_id: int, dealer_seat_no: int) -> Game:
        room_stmt = select(Room).where(Room.id == room_id)
        room_result = await self.db.execute(room_stmt)
        room = room_result.scalar_one_or_none()
        if room is None:
            raise ValueError("Room not found")

        players_stmt = select(RoomPlayer).where(
            and_(
                RoomPlayer.room_id == room_id,
                RoomPlayer.status == "active"
            )
        )
        players_result = await self.db.execute(players_stmt)
        all_room_players = sorted(players_result.scalars().all(), key=lambda player: player.seat_no)
        room_players = []
        for busted_player in all_room_players:
            if busted_player.current_stack < room.big_blind:
                busted_player.is_ready = False
            else:
                room_players.append(busted_player)
        if len(room_players) < 2:
            raise ValueError("Need at least 2 active players to create a game")

        hand_no_stmt = select(func.count()).where(Game.room_id == room_id)
        hand_no_result = await self.db.execute(hand_no_stmt)
        hand_no = int(hand_no_result.scalar() or 0) + 1

        seats = [player.seat_no for player in room_players]
        dealer_seat = dealer_seat_no if dealer_seat_no in seats else seats[0]

        if len(seats) == 2:
            small_blind_seat = dealer_seat
            big_blind_seat = self._seat_after(seats, dealer_seat)
        else:
            small_blind_seat = self._seat_after(seats, dealer_seat)
            big_blind_seat = self._seat_after(seats, small_blind_seat)

        first_actor_seat = self._seat_after(seats, big_blind_seat)
        deck = self._build_shuffled_deck()
        players_snapshot: dict[str, dict[str, Any]] = {}

        game = Game(
            room_id=room_id,
            hand_no=hand_no,
            dealer_seat_no=dealer_seat,
            small_blind=room.small_blind,
            big_blind=room.big_blind,
            phase="preflop",
            pot_amount=0,
            main_pot_amount=0,
            side_pots=[],
            board_cards=[],
            burn_cards=[],
            current_bet_amount=0,
            action_seat_no=None,
            state_snapshot={},
            status="active"
        )
        self.db.add(game)
        await self.db.flush()

        pot_amount = 0
        for room_player in room_players:
            hole_cards = [deck.pop(), deck.pop()]
            blind_amount = 0
            stack_before = room_player.current_stack
            if room_player.seat_no == small_blind_seat:
                blind_amount = min(room.small_blind, stack_before)
            elif room_player.seat_no == big_blind_seat:
                blind_amount = min(room.big_blind, stack_before)

            stack_after = stack_before - blind_amount
            pot_amount += blind_amount

            game_player = GamePlayer(
                game_id=game.id,
                room_player_id=room_player.id,
                display_name=room_player.display_name,
                user_id=room_player.user_id,
                ai_character_id=room_player.ai_character_id,
                seat_no=room_player.seat_no,
                hole_cards=hole_cards,
                stack=stack_after,
                current_bet=blind_amount,
                total_bet=blind_amount,
                is_connected=True,
                stack_before=stack_before,
                stack_after=stack_after,
                current_round_bet=blind_amount,
                total_bet_amount=blind_amount,
                is_folded=False,
                is_all_in=stack_after == 0,
                is_eliminated=False,
                showdown_cards=[],
                profit_amount=0,
            )
            self.db.add(game_player)

            players_snapshot[str(room_player.seat_no)] = {
                "seat_no": room_player.seat_no,
                "user_id": room_player.user_id,
                "ai_character_id": room_player.ai_character_id,
                "display_name": room_player.display_name,
                "hole_cards": hole_cards,
                "stack": stack_after,
                "current_bet": blind_amount,
                "total_bet": blind_amount,
                "is_folded": False,
                "is_all_in": stack_after == 0,
                "showdown_cards": [],
                "hand_rank_name": None,
                "hand_score_rank": None,
                "hand_score_kickers": [],
                "result": None,
                "profit_amount": 0,
                "is_winner": False,
            }

        ordered_pending = [
            seat for seat in self._ordered_from(seats, first_actor_seat)
            if self._can_player_act(players_snapshot[str(seat)])
        ]

        snapshot = {
            "phase": "preflop",
            "dealer_seat_no": dealer_seat,
            "small_blind_seat_no": small_blind_seat,
            "big_blind_seat_no": big_blind_seat,
            "small_blind": room.small_blind,
            "big_blind": room.big_blind,
            "turn_time_limit_sec": room.turn_time_limit_sec,
            "players_order": seats,
            "pending_seats": ordered_pending,
            "deck": deck,
            "board_cards": [],
            "burn_cards": [],
            "pot_amount": pot_amount,
            "current_bet_amount": room.big_blind,
            "action_seat_no": ordered_pending[0] if ordered_pending else None,
            "players": players_snapshot,
            "winner_seat_nos": [],
            "winning_hand_name": None,
        }

        game.pot_amount = pot_amount
        game.main_pot_amount = pot_amount
        game.current_bet_amount = room.big_blind
        game.action_seat_no = snapshot["action_seat_no"]
        game.action_deadline_at = self._calculate_action_deadline(snapshot)
        game.state_snapshot = snapshot

        await self.db.commit()
        await self.db.refresh(game)
        return game

    async def get_game_by_id(self, game_id: int) -> Optional[Game]:
        stmt = select(Game).where(Game.id == game_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_game_with_players(self, game_id: int) -> Optional[Game]:
        stmt = (
            select(Game)
            .options(selectinload(Game.players))
            .where(Game.id == game_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_active_game_for_room(self, room_id: int) -> Optional[Game]:
        stmt = (
            select(Game)
            .options(selectinload(Game.players))
            .where(
                and_(
                    Game.room_id == room_id,
                    Game.status == "active"
                )
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def build_game_state_response(self, game_id: int, viewer_user_id: int | None = None, *, resolve_ai: bool = True) -> GameStateResponse:
        game = await self.get_game_with_players(game_id)
        if game is None:
            raise ValueError("Game not found")
        game = await self._ensure_timeout_progress_for_game(game)
        if resolve_ai:
            game = await self._ensure_ai_progress_for_game(game)
        snapshot = self._compose_live_snapshot(game)

        room_players_stmt = select(RoomPlayer).where(
            and_(
                RoomPlayer.room_id == game.room_id,
                RoomPlayer.status == "active"
            )
        )
        room_players_result = await self.db.execute(room_players_stmt)
        room_players = room_players_result.scalars().all()
        seat_to_room_player = {player.seat_no: player for player in room_players}
        ai_ids = [player.ai_character_id for player in room_players if player.ai_character_id is not None]
        ai_map: dict[int, AICharacter] = {}
        if ai_ids:
            ai_stmt = select(AICharacter).where(AICharacter.id.in_(ai_ids))
            ai_rows = (await self.db.execute(ai_stmt)).scalars().all()
            ai_map = {ai.id: ai for ai in ai_rows}

        players_state = snapshot.get("players", {})

        my_seat_no: int | None = None
        game_players_by_seat = {player.seat_no: player for player in game.players}
        for player in game.players:
            if viewer_user_id and player.user_id == viewer_user_id:
                my_seat_no = player.seat_no
                break

        response_players: list[GamePlayerState] = []
        for seat_no in sorted(game_players_by_seat.keys()):
            db_player = game_players_by_seat[seat_no]
            state = players_state.get(str(seat_no), {})
            room_player = seat_to_room_player.get(seat_no)
            display_name = room_player.display_name if room_player else state.get("display_name", f"Seat {seat_no + 1}")
            is_me = my_seat_no == seat_no
            avatar_url = None
            if room_player and room_player.ai_character_id in ai_map:
                avatar_url = material_avatar_url(ai_map[room_player.ai_character_id].name)
            elif room_player and room_player.display_avatar_file_id:
                avatar_url = f"/api/files/{room_player.display_avatar_file_id}"

            response_players.append(
                GamePlayerState(
                    seat_no=seat_no,
                    display_name=display_name,
                    avatar_url=avatar_url,
                    is_ai=db_player.ai_character_id is not None,
                    is_owner=room_player.is_owner if room_player else False,
                    is_ready=room_player.is_ready if room_player else False,
                    hole_cards=state.get("hole_cards") if (is_me or snapshot.get("phase") == "settled") else None,
                    showdown_cards=state.get("showdown_cards"),
                    stack=state.get("stack", db_player.stack_after if db_player.stack_after is not None else db_player.stack_before),
                    current_bet=state.get("current_bet", db_player.current_round_bet),
                    is_folded=state.get("is_folded", db_player.is_folded),
                    is_all_in=state.get("is_all_in", db_player.is_all_in),
                    is_active=not state.get("is_folded", db_player.is_folded) and not db_player.is_eliminated,
                    hand_rank_name=state.get("hand_rank_name"),
                    result=state.get("result"),
                    profit_amount=state.get("profit_amount", 0),
                    is_winner=state.get("is_winner", False),
                )
            )

        my_cards = players_state.get(str(my_seat_no), {}).get("hole_cards") if my_seat_no is not None else None
        return GameStateResponse(
            id=game.id,
            room_id=game.room_id,
            phase=snapshot.get("phase", game.phase),
            status=game.status,
            dealer_seat_no=snapshot.get("dealer_seat_no", game.dealer_seat_no),
            small_blind_seat_no=snapshot.get("small_blind_seat_no"),
            big_blind_seat_no=snapshot.get("big_blind_seat_no"),
            small_blind=snapshot.get("small_blind", game.small_blind),
            big_blind=snapshot.get("big_blind", game.big_blind),
            board_cards=snapshot.get("board_cards", game.board_cards or []),
            pot_amount=snapshot.get("pot_amount", game.pot_amount),
            current_bet_amount=snapshot.get("current_bet_amount", game.current_bet_amount),
            action_seat_no=snapshot.get("action_seat_no", game.action_seat_no),
            players=response_players,
            my_seat_no=my_seat_no,
            my_cards=my_cards,
            winner_seat_nos=snapshot.get("winner_seat_nos", []),
            winning_hand_name=snapshot.get("winning_hand_name"),
            battle_ended=bool(snapshot.get("battle_ended", False)),
            battle_end_reason=snapshot.get("battle_end_reason"),
        )

    async def record_action(
        self,
        game_id: int,
        seat_no: int,
        action_type: str,
        amount: int = 0,
        actor_type: str = "user",
        extra: Optional[dict] = None
    ) -> GameAction:
        count_stmt = select(func.count()).where(GameAction.game_id == game_id)
        count_result = await self.db.execute(count_stmt)
        action_no = int(count_result.scalar() or 0) + 1

        game = await self.get_game_by_id(game_id)
        phase = game.phase if game else "unknown"

        action = GameAction(
            game_id=game_id,
            seat_no=seat_no,
            actor_type=actor_type,
            action_type=action_type,
            phase=phase,
            amount=amount or 0,
            action_no=action_no,
            extra=extra or {},
        )
        self.db.add(action)
        await self.db.flush()
        return action

    async def process_action(self, game_id: int, user_id: int, action: str, amount: int | None = None) -> Game:
        game = await self.get_game_with_players(game_id)
        if game is None:
            raise ValueError("Game not found")
        game = await self._ensure_timeout_progress_for_game(game)
        if game.status != "active":
            raise ValueError("Game is not active")

        acting_player = next((player for player in game.players if player.user_id == user_id), None)
        if acting_player is None:
            raise ValueError("You are not seated in this game")

        snapshot = self._compose_live_snapshot(game)
        acting_state = snapshot.get("players", {}).get(str(acting_player.seat_no))
        if acting_state is None:
            raise ValueError("Player state not found")

        if snapshot.get("action_seat_no") != acting_player.seat_no:
            raise ValueError("It is not your turn")

        normalized_action = action.lower()
        self._apply_action_to_snapshot(snapshot, acting_player.seat_no, normalized_action, amount or 0)
        await self.record_action(game_id, acting_player.seat_no, normalized_action, amount or 0, actor_type="user")
        # AI resolution is driven by the frontend stepping loop, not here.
        await self._sync_snapshot_to_db(game, snapshot)
        return game

    def _calculate_action_deadline(self, snapshot: dict) -> datetime | None:
        if snapshot.get("action_seat_no") is None:
            return None
        timeout_seconds = int(snapshot.get("turn_time_limit_sec") or DEFAULT_ACTION_TIMEOUT_SECONDS)
        timeout_seconds = max(5, timeout_seconds)
        return self._utc_now() + timedelta(seconds=timeout_seconds)

    def _choose_timeout_action(self, player_state: dict, snapshot: dict) -> tuple[str, int]:
        to_call = max(0, int(snapshot.get("current_bet_amount", 0)) - int(player_state.get("current_bet", 0)))
        if to_call <= 0:
            return "check", 0
        return "fold", 0

    async def _ensure_timeout_progress_for_game(self, game: Game) -> Game:
        if game.status != "active":
            return game

        snapshot = self._compose_live_snapshot(game)
        changed = False
        while snapshot.get("action_seat_no") is not None:
            deadline = game.action_deadline_at
            if deadline is None or deadline > self._utc_now():
                break

            seat_no = snapshot["action_seat_no"]
            player_state = snapshot["players"].get(str(seat_no))
            if not player_state:
                break

            action, amount = self._choose_timeout_action(player_state, snapshot)
            self._apply_action_to_snapshot(snapshot, seat_no, action, amount)
            await self.record_action(
                game.id,
                seat_no,
                action,
                amount,
                actor_type="system",
                extra={"decision_source": "timeout", "reason": "Turn timed out"},
            )
            changed = True

        if changed:
            await self._sync_snapshot_to_db(game, snapshot)
            refreshed = await self.get_game_with_players(game.id)
            return refreshed or game

        if game.action_seat_no is not None and game.action_deadline_at is None:
            game.action_deadline_at = self._calculate_action_deadline(snapshot)
            await self.db.commit()
            await self.db.refresh(game)
        return game

    async def ensure_ai_progress(self, game_id: int) -> Game:
        lock = _GAME_AI_LOCKS.setdefault(game_id, asyncio.Lock())
        async with lock:
            game = await self.get_game_with_players(game_id)
            if game is None:
                raise ValueError("Game not found")
            return await self._ensure_ai_progress_for_game(game)

    async def _ensure_ai_progress_for_game(self, game: Game) -> Game:
        snapshot = self._compose_live_snapshot(game)
        changed = await self._resolve_ai_turns(game, snapshot)
        if changed:
            await self._sync_snapshot_to_db(game, snapshot)
        return game

    def _compose_live_snapshot(self, game: Game) -> dict:
        snapshot = copy.deepcopy(game.state_snapshot or {})
        snapshot["phase"] = game.phase
        snapshot["board_cards"] = list(game.board_cards or [])
        snapshot["burn_cards"] = list(game.burn_cards or [])
        snapshot["pot_amount"] = game.pot_amount
        snapshot["current_bet_amount"] = game.current_bet_amount
        snapshot["action_seat_no"] = game.action_seat_no
        snapshot["small_blind"] = snapshot.get("small_blind", game.small_blind)
        snapshot["big_blind"] = snapshot.get("big_blind", game.big_blind)

        if "players_order" not in snapshot:
            snapshot["players_order"] = sorted(player.seat_no for player in game.players)
        if "players" not in snapshot:
            snapshot["players"] = {}

        for db_player in game.players:
            state = snapshot["players"].setdefault(str(db_player.seat_no), {})
            state["seat_no"] = db_player.seat_no
            state["user_id"] = db_player.user_id
            state["ai_character_id"] = db_player.ai_character_id
            state["display_name"] = db_player.display_name or state.get("display_name") or f"Seat {db_player.seat_no + 1}"
            state["hole_cards"] = list(state.get("hole_cards") or db_player.hole_cards or [])
            state["stack"] = db_player.stack_after if db_player.stack_after is not None else (db_player.stack or 0)
            state["current_bet"] = db_player.current_round_bet if db_player.current_round_bet is not None else (db_player.current_bet or 0)
            state["total_bet"] = db_player.total_bet_amount if db_player.total_bet_amount is not None else (db_player.total_bet or 0)
            state["is_folded"] = db_player.is_folded
            state["is_all_in"] = db_player.is_all_in
            state["showdown_cards"] = list(db_player.showdown_cards or state.get("showdown_cards") or [])
            state["hand_rank_name"] = db_player.hand_rank or state.get("hand_rank_name")
            state["hand_score_rank"] = db_player.hand_score if db_player.hand_score is not None else state.get("hand_score_rank")
            state["result"] = db_player.result or state.get("result")
            state["profit_amount"] = db_player.profit_amount
            state["is_winner"] = state.get("is_winner", False)

        return snapshot

    async def _resolve_ai_turns(self, game: Game, snapshot: dict) -> bool:
        """Resolve at most ONE AI action. Frontend drives the stepping loop."""
        if game.status != "active" or snapshot.get("action_seat_no") is None:
            return False

        seat_no = snapshot["action_seat_no"]
        player_state = snapshot["players"].get(str(seat_no))
        if not player_state or player_state.get("user_id") is not None:
            return False

        ai_character = None
        ai_character_id = player_state.get("ai_character_id")
        if ai_character_id is not None:
            ai_character = await self.db.get(AICharacter, ai_character_id)

        action, amount, reason, source = await self._decide_ai_action(game, player_state, snapshot, ai_character)
        logger.warning(
            "AI step resolved game_id=%s seat_no=%s ai_id=%s source=%s action=%s amount=%s reason=%s",
            game.id,
            seat_no,
            ai_character_id,
            source,
            action,
            amount,
            reason,
        )
        self._apply_action_to_snapshot(snapshot, seat_no, action, amount)
        await self.record_action(
            game.id,
            seat_no,
            action,
            amount,
            actor_type="ai",
            extra={"decision_source": source, "reason": reason} if reason or source else None,
        )
        return True

    async def _decide_ai_action(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        ai_character: AICharacter | None,
    ) -> tuple[str, int, str, str]:
        legal_actions = self._get_ai_decision_actions(game, player_state, snapshot, ai_character)
        if not legal_actions:
            return "fold", 0, "No legal actions available.", "fallback"

        action, amount, reason = self._decide_ai_action_with_rules(
            game,
            player_state,
            snapshot,
            ai_character,
            legal_actions,
        )
        return action, amount, reason, "rules"

    def _estimate_hand_strength(self, hole_cards: list[str], board_cards: list[str]) -> float:
        if len(board_cards) >= 3:
            score = evaluate_hand(self._card_objects(hole_cards), self._card_objects(board_cards))
            return min(0.98, (score[0] + 1) / 10)

        return self._estimate_preflop_strength(hole_cards)

    def _evaluate_ai_hand_context(self, game: Game, player_state: dict, snapshot: dict) -> dict[str, Any]:
        hole_cards = player_state["hole_cards"]
        board_cards = snapshot["board_cards"]
        active_opponents = [
            seat for seat in snapshot["players_order"]
            if seat != player_state["seat_no"]
            and self._is_player_available(snapshot["players"][str(seat)])
        ]
        opponent_count = max(1, len(active_opponents))
        current_rank = 0
        current_kickers: list[int] = []
        current_hand_name = "PREFLOP"
        if len(board_cards) >= 3:
            score = evaluate_hand(self._card_objects(hole_cards), self._card_objects(board_cards))
            current_rank = score[0]
            current_kickers = list(score[1])
            current_hand_name = HAND_RANK_NAMES.get(current_rank, "UNKNOWN")

        preflop_strength = self._estimate_preflop_strength(hole_cards)
        equity = self._estimate_showdown_equity(hole_cards, board_cards, opponent_count)
        draw_score = self._estimate_draw_score(hole_cards, board_cards)
        nut_score = self._estimate_nut_advantage(current_rank, current_kickers, board_cards)
        made_strength = current_rank / 9 if len(board_cards) >= 3 else preflop_strength
        pressure = self._table_pressure(game, player_state, snapshot)
        bluff_catcher = (
            len(board_cards) >= 3
            and current_rank in {1, 2}
            and equity >= 0.34
            and pressure <= 0.62
        )

        return {
            "equity": equity,
            "draw_score": draw_score,
            "current_rank": current_rank,
            "current_hand_name": current_hand_name,
            "made_strength": made_strength,
            "nut_score": nut_score,
            "pressure": pressure,
            "bluff_catcher": bluff_catcher,
            "opponent_count": opponent_count,
            "preflop_strength": preflop_strength,
            "strength": max(equity, made_strength * 0.72 + draw_score * 0.22),
        }

    def _estimate_showdown_equity(self, hole_cards: list[str], board_cards: list[str], opponent_count: int) -> float:
        if len(board_cards) < 3:
            base = self._estimate_preflop_strength(hole_cards)
            multiway_penalty = max(0, opponent_count - 1) * 0.055
            return max(0.05, min(0.92, base - multiway_penalty))

        known = set(hole_cards + board_cards)
        deck = [card for card in self._build_deck() if card not in known]
        cards_to_come = max(0, 5 - len(board_cards))
        board_samples = list(combinations(deck, cards_to_come)) if cards_to_come <= 1 else []
        if not board_samples:
            step = max(1, len(deck) // 18)
            board_samples = []
            for index, combo in enumerate(combinations(deck, cards_to_come)):
                if index % step == 0:
                    board_samples.append(combo)
                if len(board_samples) >= 24:
                    break

        wins = 0.0
        total = 0
        hero_hole = self._card_objects(hole_cards)
        for board_extra in board_samples or [()]:
            final_board_codes = board_cards + list(board_extra)
            final_board = self._card_objects(final_board_codes)
            hero_score = evaluate_hand(hero_hole, final_board)
            remaining = [card for card in deck if card not in board_extra]
            opponent_samples = list(combinations(remaining, 2))
            if len(opponent_samples) > 42:
                stride = max(1, len(opponent_samples) // 42)
                opponent_samples = opponent_samples[::stride][:42]

            board_win = 0.0
            board_total = 0
            for opp_hole_codes in opponent_samples:
                opp_score = evaluate_hand(self._card_objects(list(opp_hole_codes)), final_board)
                comparison = self._compare_hand_scores(hero_score, opp_score)
                if comparison > 0:
                    result = 1.0
                elif comparison == 0:
                    result = 0.5
                else:
                    result = 0.0
                board_win += result
                board_total += 1
            if board_total:
                single_opponent_equity = board_win / board_total
                if opponent_count == 1:
                    wins += single_opponent_equity
                else:
                    wins += single_opponent_equity ** max(1, opponent_count)
                total += 1

        if total == 0:
            return self._estimate_preflop_strength(hole_cards)
        return max(0.01, min(0.99, wins / total))

    def _estimate_draw_score(self, hole_cards: list[str], board_cards: list[str]) -> float:
        if len(board_cards) < 3:
            return 0.0
        cards = self._card_objects(hole_cards + board_cards)
        suits: dict[str, int] = {}
        for card in cards:
            suits[card.suit.value] = suits.get(card.suit.value, 0) + 1
        flush_draw = max(suits.values(), default=0) == 4

        ranks = {card.rank.value_int for card in cards}
        if 14 in ranks:
            ranks.add(1)
        open_ender = False
        gutshot = False
        for start in range(1, 11):
            window = set(range(start, start + 5))
            hits = len(window & ranks)
            missing = sorted(window - ranks)
            if hits == 4:
                if missing and missing[0] in {start, start + 4}:
                    open_ender = True
                else:
                    gutshot = True

        score = 0.0
        if flush_draw:
            score += 0.18
        if open_ender:
            score += 0.16
        elif gutshot:
            score += 0.08
        return min(0.34, score)

    def _estimate_nut_advantage(self, rank: int, kickers: list[int], board_cards: list[str]) -> float:
        if rank >= 5:
            return 0.95
        if rank == 4:
            return 0.86
        if rank == 3:
            return 0.72
        if rank == 2:
            return 0.58
        if rank == 1:
            top_pair = bool(kickers and board_cards and kickers[0] >= max(Card.from_string(card).rank.value_int for card in board_cards))
            return 0.48 if top_pair else 0.34
        return 0.18

    def _table_pressure(self, game: Game, player_state: dict, snapshot: dict) -> float:
        to_call = max(0, snapshot["current_bet_amount"] - player_state["current_bet"])
        if to_call <= 0:
            return 0.0
        stack = max(1, player_state["stack"])
        pot = max(1, snapshot["pot_amount"])
        return max(0.0, min(1.0, max(to_call / stack, to_call / pot)))

    def _compare_hand_scores(self, a: tuple[int, list[int]], b: tuple[int, list[int]]) -> int:
        if a[0] != b[0]:
            return 1 if a[0] > b[0] else -1
        for left, right in zip(a[1], b[1]):
            if left != right:
                return 1 if left > right else -1
        if len(a[1]) != len(b[1]):
            return 1 if len(a[1]) > len(b[1]) else -1
        return 0

    def _estimate_preflop_strength(self, hole_cards: list[str]) -> float:
        cards = [Card.from_string(code) for code in hole_cards]
        ranks = sorted([card.rank.value_int for card in cards], reverse=True)
        high, low = ranks[0], ranks[1]
        suited = cards[0].suit == cards[1].suit
        pair = high == low
        gap = high - low

        if pair:
            pair_scores = {
                14: 0.94, 13: 0.91, 12: 0.88, 11: 0.84, 10: 0.8,
                9: 0.74, 8: 0.69, 7: 0.64, 6: 0.59, 5: 0.55,
                4: 0.5, 3: 0.45, 2: 0.41,
            }
            return pair_scores.get(high, 0.4)

        broadway_count = sum(1 for rank in ranks if rank >= 10)
        score = 0.18
        score += max(0, (high - 8)) * 0.045
        score += max(0, (low - 7)) * 0.028
        if suited:
            score += 0.045
        if gap == 1:
            score += 0.03
        elif gap == 2:
            score += 0.015
        elif gap >= 5:
            score -= 0.06
        if broadway_count == 2:
            score += 0.08
        elif broadway_count == 1:
            score += 0.025

        premium_non_pairs = {
            (14, 13): 0.86,
            (14, 12): 0.77,
            (14, 11): 0.73,
            (13, 12): 0.7,
            (13, 11): 0.66,
            (12, 11): 0.63,
        }
        if (high, low) in premium_non_pairs:
            score = max(score, premium_non_pairs[(high, low)] + (0.03 if suited else 0.0))

        weak_offsuit = {
            (11, 7), (10, 6), (10, 5), (9, 6), (9, 5), (8, 6), (8, 5), (7, 5), (7, 4),
        }
        if not suited and (high, low) in weak_offsuit:
            score -= 0.12

        return max(0.12, min(0.9, score))

    def _preflop_notation(self, hole_cards: list[str]) -> str:
        cards = [Card.from_string(code) for code in hole_cards]
        ranks = sorted([card.rank.value[1] for card in cards], key=lambda value: "23456789TJQKA".index(value), reverse=True)
        if ranks[0] == ranks[1]:
            return f"{ranks[0]}{ranks[1]}"
        suited = "s" if cards[0].suit == cards[1].suit else "o"
        return f"{ranks[0]}{ranks[1]}{suited}"

    def _preflop_gto_plan(
        self,
        hole_cards: list[str],
        to_call: int,
        pot_amount: int,
        position_factor: float,
        profile: dict[str, float | str],
        big_blind: int,
        active_opponents: int,
    ) -> dict[str, float | str]:
        notation = self._preflop_notation(hole_cards)
        strength = self._estimate_preflop_strength(hole_cards)
        cards = [Card.from_string(code) for code in hole_cards]
        ranks = sorted([card.rank.value_int for card in cards], reverse=True)
        high, low = ranks
        pair = high == low
        suited = cards[0].suit == cards[1].suit
        gap = high - low
        aggression = float(profile["aggression"])
        stickiness = float(profile["stickiness"])
        price_bb = to_call / max(1, big_blind)
        pot_price = to_call / max(1, pot_amount + to_call)

        premium = pair and high >= 11 or notation in {"AKs", "AKo", "AQs", "KQs"}
        strong_broadway = high >= 13 and low >= 10 or (high >= 12 and low >= 11)
        playable_suited = suited and (high >= 10 or gap <= 3 or low >= 7)
        playable_connector = gap <= 2 and high >= 8
        ace_wheel = high == 14 and low <= 5 and suited
        small_pair = pair and high >= 2

        open_raise = 0.0
        defend_call = 0.0
        trap = 0.0

        if premium:
            open_raise = 0.86
            defend_call = 0.82
            trap = 0.18 if notation in {"AA", "KK", "AKs"} else 0.08
        elif pair and high >= 8:
            open_raise = 0.66
            defend_call = 0.72
        elif small_pair:
            open_raise = 0.38 + high * 0.018
            defend_call = 0.64
        elif strong_broadway:
            open_raise = 0.54 + (0.06 if suited else 0.0)
            defend_call = 0.68 + (0.05 if suited else 0.0)
        elif ace_wheel or playable_suited:
            open_raise = 0.36 + (position_factor - 1.0) * 0.28 + aggression * 0.04
            defend_call = 0.58 + stickiness * 0.08
        elif playable_connector:
            open_raise = 0.30 + (position_factor - 1.0) * 0.22
            defend_call = 0.50 + stickiness * 0.08
        elif high >= 14 or high >= 12 and suited:
            open_raise = 0.24 + (position_factor - 1.0) * 0.18
            defend_call = 0.44 + stickiness * 0.08
        else:
            defend_call = 0.18 + max(0.0, 0.16 - pot_price) + stickiness * 0.06

        if price_bb <= 1:
            defend_call += 0.18
        elif price_bb <= 2.5:
            defend_call += 0.09
        elif price_bb >= 5:
            defend_call -= 0.18

        if active_opponents >= 3:
            open_raise -= 0.08
            defend_call += 0.04 if suited or pair else -0.06

        open_raise += max(0.0, position_factor - 1.0) * 0.22
        open_raise += max(0.0, aggression - 1.0) * 0.08

        return {
            "notation": notation,
            "strength": strength,
            "raise": max(0.0, min(0.95, open_raise)),
            "call": max(0.0, min(0.95, defend_call)),
            "trap": max(0.0, min(0.45, trap + max(0.0, stickiness - 0.5) * 0.08)),
        }

    def _board_texture_score(self, board_cards: list[str]) -> float:
        if len(board_cards) < 3:
            return 0.0
        cards = [Card.from_string(code) for code in board_cards]
        suits: dict[str, int] = {}
        ranks = {card.rank.value_int for card in cards}
        for card in cards:
            suits[card.suit.value] = suits.get(card.suit.value, 0) + 1
        if 14 in ranks:
            ranks.add(1)

        texture = 0.0
        max_suit = max(suits.values(), default=0)
        if max_suit >= 3:
            texture += 0.28
        elif max_suit == 2:
            texture += 0.12

        for start in range(1, 11):
            hits = len(set(range(start, start + 5)) & ranks)
            if hits >= 4:
                texture += 0.28
                break
            if hits == 3:
                texture += 0.12

        paired = len(ranks) < len(board_cards) + (1 if any(Card.from_string(code).rank.value_int == 14 for code in board_cards) else 0)
        if paired:
            texture += 0.10
        high_cards = sum(1 for card in cards if card.rank.value_int >= 10)
        texture += min(0.18, high_cards * 0.06)
        return max(0.0, min(1.0, texture))

    def _cfr_plus_policy(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        legal_actions: list[str],
        context: dict[str, Any],
        profile: dict[str, float | str],
        pot_odds: float,
        position_factor: float,
    ) -> dict[str, float]:
        """A tiny CFR+-style regret-matching layer over coarse poker abstractions."""
        if not legal_actions:
            return {}

        phase = str(snapshot["phase"])
        equity = float(context["equity"])
        draw_score = float(context["draw_score"])
        nut_score = float(context["nut_score"])
        pressure = float(context["pressure"])
        made_strength = float(context["made_strength"])
        aggression = float(profile["aggression"])
        stickiness = float(profile["stickiness"])
        board_texture = self._board_texture_score(snapshot["board_cards"])

        if phase == "preflop":
            preflop = self._preflop_gto_plan(
                player_state["hole_cards"],
                max(0, snapshot["current_bet_amount"] - player_state["current_bet"]),
                max(1, snapshot["pot_amount"]),
                position_factor,
                profile,
                game.big_blind,
                max(1, int(context["opponent_count"])),
            )
            hand_bucket = float(preflop["strength"])
            positive_regrets = {
                "fold": max(0.0, 0.30 - hand_bucket - float(preflop["call"]) * 0.18),
                "check": max(0.0, 0.28 + (0.42 - hand_bucket)),
                "call": max(0.0, float(preflop["call"]) + hand_bucket * 0.34 - pot_odds * 0.55),
                "bet": max(0.0, float(preflop["raise"]) * 0.70),
                "raise": max(0.0, float(preflop["raise"]) + aggression * 0.08 - pressure * 0.20),
                "all_in": max(0.0, hand_bucket - 0.74),
            }
        else:
            value_pressure = max(equity, made_strength * 0.75 + nut_score * 0.22)
            draw_pressure = draw_score * (1.35 if board_texture >= 0.35 else 1.05)
            positive_regrets = {
                "fold": max(0.0, pot_odds + pressure * 0.55 - equity - draw_score * 0.45 - stickiness * 0.06),
                "check": max(0.0, 0.35 - value_pressure + pressure * 0.12),
                "call": max(0.0, equity + draw_score * 0.72 + stickiness * 0.08 - pot_odds * 0.92),
                "bet": max(0.0, value_pressure * 0.70 + draw_pressure * 0.55 + aggression * 0.08 - pressure * 0.15),
                "raise": max(0.0, value_pressure * 0.86 + draw_pressure * 0.64 + aggression * 0.10 - pressure * 0.34),
                "all_in": max(0.0, value_pressure - 0.72 + max(0.0, 0.28 - pressure)),
            }

        filtered = {action: positive_regrets.get(action, 0.0) for action in legal_actions}
        regret_sum = sum(filtered.values())
        if regret_sum <= 0:
            even = 1.0 / len(legal_actions)
            return {action: even for action in legal_actions}
        return {action: regret / regret_sum for action, regret in filtered.items()}

    async def _decide_ai_action_via_lmstudio(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        ai_character: AICharacter | None,
        legal_actions: list[str],
    ) -> tuple[str, int, str] | None:
        system_prompt, user_prompt = self._build_lmstudio_prompts(
            game,
            player_state,
            snapshot,
            ai_character,
            legal_actions,
        )
        headers = {
            "Authorization": f"Bearer {settings.AI_LMSTUDIO_API_KEY}",
            "Content-Type": "application/json",
        }
        body = {
            "model": settings.AI_LMSTUDIO_MODEL,
            "temperature": 0.45,
            "max_tokens": settings.AI_LMSTUDIO_MAX_TOKENS,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        base_urls = self._lmstudio_base_urls()
        response = None
        last_error: Exception | None = None
        for base_url in base_urls:
            logger.warning(
                "LMStudio request game_id=%s seat_no=%s model=%s base_url=%s legal_actions=%s phase=%s hole_cards=%s board_cards=%s current_bet=%s player_bet=%s stack=%s",
                game.id,
                player_state.get("seat_no"),
                settings.AI_LMSTUDIO_MODEL,
                base_url,
                legal_actions,
                snapshot.get("phase"),
                player_state.get("hole_cards"),
                snapshot.get("board_cards"),
                snapshot.get("current_bet_amount"),
                player_state.get("current_bet"),
                player_state.get("stack"),
            )
            try:
                async with httpx.AsyncClient(timeout=settings.AI_LMSTUDIO_TIMEOUT_SECONDS) as client:
                    response = await client.post(
                        f"{base_url.rstrip('/')}/chat/completions",
                        headers=headers,
                        json=body,
                    )
                    response.raise_for_status()
                break
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "LMStudio request failed game_id=%s seat_no=%s base_url=%s error_type=%s error_repr=%r",
                    game.id,
                    player_state.get("seat_no"),
                    base_url,
                    type(exc).__name__,
                    exc,
                )
                response = None

        if response is None:
            logger.warning(
                "LMStudio all endpoints failed game_id=%s seat_no=%s tried=%s",
                game.id,
                player_state.get("seat_no"),
                base_urls,
            )
            return None

        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            if isinstance(content, list):
                content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
            parsed = self._parse_lmstudio_json(content)
            if parsed is None:
                logger.warning(
                    "LMStudio response parse failed game_id=%s seat_no=%s raw=%s",
                    game.id,
                    player_state.get("seat_no"),
                    content,
                )
                return None
            action = self._normalize_llm_action(str(parsed.get("action", "")))
            amount = int(parsed.get("amount", 0) or 0)
            reason = str(parsed.get("reason", "")).strip()
            logger.warning(
                "LMStudio response game_id=%s seat_no=%s action=%s amount=%s reason=%s",
                game.id,
                player_state.get("seat_no"),
                action,
                amount,
                reason,
            )
            sanitized = self._sanitize_ai_decision(
                game,
                player_state,
                snapshot,
                ai_character,
                action,
                amount,
                legal_actions,
                reason,
            )
            logger.warning(
                "LMStudio sanitized game_id=%s seat_no=%s raw_action=%s raw_amount=%s final_action=%s final_amount=%s final_reason=%s legal_actions=%s",
                game.id,
                player_state.get("seat_no"),
                action,
                amount,
                sanitized[0],
                sanitized[1],
                sanitized[2],
                legal_actions,
            )
            return sanitized
        except Exception as exc:
            logger.warning(
                "LMStudio response handling failed game_id=%s seat_no=%s error=%s",
                game.id,
                player_state.get("seat_no"),
                exc,
            )
            return None

    def _lmstudio_base_urls(self) -> list[str]:
        configured = settings.AI_LMSTUDIO_BASE_URL.strip()
        fallbacks = [
            configured,
            "http://198.18.0.1:1234/v1",
            "http://127.0.0.1:1234/v1",
        ]
        ordered: list[str] = []
        seen: set[str] = set()
        for item in fallbacks:
            normalized = item.rstrip("/")
            if normalized and normalized not in seen:
                ordered.append(normalized)
                seen.add(normalized)
        return ordered

    def _decide_ai_action_with_rules(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        ai_character: AICharacter | None,
        legal_actions: list[str],
    ) -> tuple[str, int, str]:
        if not legal_actions:
            return "fold", 0, "No legal actions available."

        to_call = max(0, snapshot["current_bet_amount"] - player_state["current_bet"])
        pot_amount = max(1, snapshot["pot_amount"])
        pot_odds = to_call / (pot_amount + to_call) if to_call > 0 else 0.0
        context = self._evaluate_ai_hand_context(game, player_state, snapshot)
        equity = float(context["equity"])
        draw_score = float(context["draw_score"])
        made_strength = float(context["made_strength"])
        strength = float(context["strength"])
        nut_score = float(context["nut_score"])
        pressure = float(context["pressure"])
        current_rank = int(context["current_rank"])
        current_hand_name = str(context["current_hand_name"])
        bluff_catcher = bool(context["bluff_catcher"])
        profile = self._ai_rule_profile(ai_character)
        personality = str(profile["personality"])
        aggression = float(profile["aggression"])
        bluff_frequency = float(profile["bluff_frequency"])
        stickiness = float(profile["stickiness"])
        difficulty = ai_character.difficulty if ai_character else 5
        position_factor = self._ai_position_factor(player_state["seat_no"], snapshot)
        board_texture = self._board_texture_score(snapshot["board_cards"])
        cfr_policy = self._cfr_plus_policy(
            game,
            player_state,
            snapshot,
            legal_actions,
            context,
            profile,
            pot_odds,
            position_factor,
        )
        active_opponents = max(1, len([
            seat for seat in snapshot["players_order"]
            if seat != player_state["seat_no"]
            and self._is_player_available(snapshot["players"][str(seat)])
        ]))
        stack_bb = player_state["stack"] / max(1, game.big_blind)
        cheap_price = to_call <= max(game.big_blind * 2, int(pot_amount * 0.18))
        deterministic_roll = self._ai_decision_roll(game, player_state, snapshot)

        continue_threshold = float(profile["continue_threshold"])
        continue_threshold -= (position_factor - 1.0) * 0.08
        continue_threshold += max(0, active_opponents - 1) * 0.025
        continue_threshold -= max(0, difficulty - 5) * 0.006
        continue_threshold += pressure * 0.08
        continue_threshold = max(0.16, min(0.62, continue_threshold))

        raise_threshold = float(profile["raise_threshold"])
        raise_threshold -= (position_factor - 1.0) * 0.06
        raise_threshold -= max(0, aggression - 1.0) * 0.05
        raise_threshold = max(0.42, min(0.88, raise_threshold))

        pressure_threshold = max(0.34, raise_threshold - 0.14)
        semi_bluff_ready = draw_score >= 0.16 and equity >= 0.28
        bluff_window = 0.20 + bluff_frequency * 0.34
        should_bluff = (
            deterministic_roll < bluff_frequency
            and active_opponents <= 2
            and pressure <= 0.48
            and made_strength < 0.34
            and equity <= bluff_window
        )
        should_counter_bluff = (
            bluff_catcher
            and to_call > 0
            and pressure <= 0.42 + stickiness * 0.08
            and deterministic_roll < 0.34 + stickiness * 0.16
        )
        preflop_plan = self._preflop_gto_plan(
            player_state["hole_cards"],
            to_call,
            pot_amount,
            position_factor,
            profile,
            game.big_blind,
            active_opponents,
        )

        if to_call == 0:
            if snapshot["phase"] == "preflop" and "raise" in legal_actions:
                if preflop_plan["raise"] >= 0.56 or cfr_policy.get("raise", 0.0) >= 0.42:
                    amount = self._suggest_raise_amount(game, player_state, snapshot, preflop_plan["strength"], aggression)
                    amount = self._cap_ai_raise_amount(game, player_state, snapshot, amount, personality, "value")
                    if amount > 0:
                        return "raise", amount, f"{personality}: GTO open/3-bet range with {preflop_plan['notation']}."
                if preflop_plan["trap"] >= 0.58 and deterministic_roll < preflop_plan["trap"]:
                    return "check", 0, f"{personality}: balances the big blind range with {preflop_plan['notation']}."

            if "bet" in legal_actions:
                has_value_hand = len(snapshot["board_cards"]) < 3 or current_rank >= 1 or nut_score >= 0.72
                wet_board_value = board_texture >= 0.44 and (current_rank >= 2 or equity >= raise_threshold - 0.04)
                if has_value_hand and (equity >= raise_threshold or nut_score >= 0.72 or wet_board_value):
                    amount = self._suggest_bet_amount(game, player_state, snapshot, aggression, big_hand=True)
                    amount = self._cap_ai_bet_amount(game, player_state, snapshot, amount, personality, "value")
                    return "bet", amount, f"{personality}: value bet {current_hand_name}, equity {equity:.0%}, texture {board_texture:.0%}."
                if (semi_bluff_ready or cfr_policy.get("bet", 0.0) >= 0.34) and personality in {"loose_aggressive", "maniac", "tight_aggressive", "balanced"}:
                    amount = self._suggest_bet_amount(game, player_state, snapshot, aggression, big_hand=False)
                    amount = self._cap_ai_bet_amount(game, player_state, snapshot, amount, personality, "semi_bluff")
                    return "bet", amount, f"{personality}: semi-bluff with draw/equity pressure."
                if personality in {"loose_aggressive", "maniac", "tight_aggressive"} and equity >= pressure_threshold:
                    amount = self._suggest_bet_amount(game, player_state, snapshot, aggression, big_hand=False)
                    amount = self._cap_ai_bet_amount(game, player_state, snapshot, amount, personality, "pressure")
                    return "bet", amount, f"{personality}: pressure bet, equity {equity:.0%}."
                if should_bluff:
                    amount = self._suggest_bet_amount(game, player_state, snapshot, aggression, big_hand=False)
                    amount = self._cap_ai_bet_amount(game, player_state, snapshot, amount, personality, "bluff")
                    return "bet", amount, f"{personality}: bluff stab versus weak field."
            return "check", 0, f"{personality}: checks {current_hand_name}, equity {equity:.0%}."

        if "raise" in legal_actions:
            if snapshot["phase"] == "preflop" and preflop_plan["raise"] >= 0.52:
                amount = self._suggest_raise_amount(game, player_state, snapshot, preflop_plan["strength"], aggression)
                amount = self._cap_ai_raise_amount(game, player_state, snapshot, amount, personality, "value")
                if amount > 0:
                    return "raise", amount, f"{personality}: GTO 3-bet/open pressure with {preflop_plan['notation']}."

            has_value_hand = len(snapshot["board_cards"]) < 3 or current_rank >= 1 or nut_score >= 0.78
            if has_value_hand and (equity >= raise_threshold or nut_score >= 0.78 or cfr_policy.get("raise", 0.0) >= 0.48):
                amount = self._suggest_raise_amount(game, player_state, snapshot, max(equity, made_strength), aggression)
                amount = self._cap_ai_raise_amount(game, player_state, snapshot, amount, personality, "value")
                if amount > 0:
                    return "raise", amount, f"{personality}: value raise {current_hand_name}, equity {equity:.0%}."
            if (semi_bluff_ready or cfr_policy.get("raise", 0.0) >= 0.38) and personality in {"loose_aggressive", "maniac", "tight_aggressive"} and to_call <= pot_amount * 0.46:
                amount = self._suggest_raise_amount(game, player_state, snapshot, max(equity, 0.44), aggression)
                amount = self._cap_ai_raise_amount(game, player_state, snapshot, amount, personality, "semi_bluff")
                if amount > 0:
                    return "raise", amount, f"{personality}: semi-bluff raise."
            if personality in {"loose_aggressive", "maniac", "tight_aggressive"} and equity >= pressure_threshold and to_call <= pot_amount * 0.36:
                amount = self._suggest_raise_amount(game, player_state, snapshot, max(equity, 0.42), aggression)
                amount = self._cap_ai_raise_amount(game, player_state, snapshot, amount, personality, "pressure")
                if amount > 0:
                    return "raise", amount, f"{personality}: pressure raise at acceptable price."
            if personality in {"loose_aggressive", "maniac"} and should_bluff:
                amount = self._suggest_raise_amount(game, player_state, snapshot, 0.42, aggression)
                amount = self._cap_ai_raise_amount(game, player_state, snapshot, amount, personality, "bluff")
                if amount > 0:
                    return "raise", amount, f"{personality}: counter-pressure bluff raise."

        if "all_in" in legal_actions and player_state["stack"] <= max(game.big_blind * 8, pot_amount // 2) and equity >= 0.58:
            return "all_in", 0, f"{personality}: short stack jam, equity {equity:.0%}."

        if "call" in legal_actions:
            pot_odds_threshold = pot_odds * (1.02 - min(0.38, stickiness * 0.2))
            gto_defend_bonus = float(preflop_plan["call"]) if snapshot["phase"] == "preflop" else 0.0
            cfr_call_bonus = cfr_policy.get("call", 0.0) * 0.11
            effective_continue_threshold = continue_threshold - cfr_call_bonus
            if snapshot["phase"] == "preflop":
                effective_continue_threshold -= min(0.16, gto_defend_bonus * 0.18)
                if to_call <= game.big_blind and preflop_plan["strength"] >= 0.18:
                    effective_continue_threshold -= 0.08
            if equity >= max(effective_continue_threshold, pot_odds_threshold):
                return "call", 0, f"{personality}: calls with equity {equity:.0%} vs pot odds {pot_odds:.0%}."
            if semi_bluff_ready and to_call <= pot_amount * (0.36 + stickiness * 0.04):
                return "call", 0, f"{personality}: calls with live draw."
            if should_counter_bluff:
                return "call", 0, f"{personality}: bluff-catcher call."
            if snapshot["phase"] == "preflop" and preflop_plan["call"] >= 0.50 and cheap_price:
                return "call", 0, f"{personality}: defends preflop range with {preflop_plan['notation']}."
            if personality in {"calling_station", "loose_passive"} and cheap_price and equity >= continue_threshold - (0.12 * stickiness):
                return "call", 0, f"{personality}: sticky defend versus small price."
            if stack_bb <= 4 and equity >= continue_threshold - 0.08 and cheap_price:
                return "call", 0, f"{personality}: short stack pot-odds call."

        if "fold" in legal_actions:
            return "fold", 0, f"{personality}: folds {current_hand_name}, equity {equity:.0%}."

        return legal_actions[0], 0, "Fallback legal action."

    def _ai_rule_profile(self, ai_character: AICharacter | None) -> dict[str, float | str]:
        raw_profile = ai_character.strategy_profile if ai_character else {}
        personality = str(raw_profile.get("personality", "tight_aggressive"))
        defaults: dict[str, dict[str, float]] = {
            "rock": {"aggression": 0.75, "bluff_frequency": 0.03, "stickiness": 0.25, "continue_threshold": 0.46, "raise_threshold": 0.82},
            "tagger": {"aggression": 1.05, "bluff_frequency": 0.08, "stickiness": 0.35, "continue_threshold": 0.41, "raise_threshold": 0.74},
            "tight_aggressive": {"aggression": 1.18, "bluff_frequency": 0.10, "stickiness": 0.42, "continue_threshold": 0.38, "raise_threshold": 0.68},
            "balanced": {"aggression": 1.0, "bluff_frequency": 0.10, "stickiness": 0.50, "continue_threshold": 0.34, "raise_threshold": 0.66},
            "loose_passive": {"aggression": 0.72, "bluff_frequency": 0.06, "stickiness": 0.90, "continue_threshold": 0.28, "raise_threshold": 0.78},
            "calling_station": {"aggression": 0.62, "bluff_frequency": 0.03, "stickiness": 1.10, "continue_threshold": 0.24, "raise_threshold": 0.84},
            "loose_aggressive": {"aggression": 1.38, "bluff_frequency": 0.20, "stickiness": 0.58, "continue_threshold": 0.30, "raise_threshold": 0.60},
            "maniac": {"aggression": 1.75, "bluff_frequency": 0.30, "stickiness": 0.62, "continue_threshold": 0.26, "raise_threshold": 0.54},
        }
        base = dict(defaults.get(personality, defaults["balanced"]))
        base["aggression"] = float(raw_profile.get("aggression_factor", base["aggression"]) or base["aggression"])
        base["bluff_frequency"] = float(raw_profile.get("bluff_frequency", base["bluff_frequency"]) or base["bluff_frequency"])
        base["aggression"] = max(0.45, min(2.0, base["aggression"]))
        base["bluff_frequency"] = max(0.0, min(0.45, base["bluff_frequency"]))
        return {"personality": personality, **base}

    def _ai_position_factor(self, seat_no: int, snapshot: dict) -> float:
        order = [
            seat for seat in snapshot["players_order"]
            if self._is_player_available(snapshot["players"][str(seat)])
        ]
        if len(order) <= 2 or seat_no not in order:
            return 1.0
        dealer = snapshot.get("dealer_seat_no", order[0])
        ordered = self._ordered_from(order, self._seat_after(order, dealer))
        if seat_no not in ordered:
            return 1.0
        ratio = ordered.index(seat_no) / max(1, len(ordered) - 1)
        return 0.88 + ratio * 0.24

    def _ai_decision_roll(self, game: Game, player_state: dict, snapshot: dict) -> float:
        seed = (
            game.id * 1000003
            + int(player_state["seat_no"]) * 9176
            + len(snapshot.get("board_cards", [])) * 271
            + int(snapshot.get("pot_amount", 0)) * 13
            + int(player_state.get("current_bet", 0))
        )
        return (seed % 1000) / 1000

    def _ai_stack_risk_ratio(self, personality: str, intent: str) -> float:
        base_by_intent = {
            "value": 0.28,
            "pressure": 0.18,
            "semi_bluff": 0.16,
            "bluff": 0.10,
        }
        personality_bonus = {
            "rock": -0.06,
            "tagger": -0.03,
            "tight_aggressive": 0.0,
            "balanced": -0.01,
            "loose_passive": -0.05,
            "calling_station": -0.07,
            "loose_aggressive": 0.05,
            "maniac": 0.09,
        }
        ratio = base_by_intent.get(intent, 0.16) + personality_bonus.get(personality, 0.0)
        return max(0.07, min(0.38, ratio))

    def _cap_ai_bet_amount(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        amount: int,
        personality: str,
        intent: str,
    ) -> int:
        stack = max(0, int(player_state["stack"]))
        if stack <= game.big_blind:
            return stack
        stack_bb = stack / max(1, game.big_blind)
        if stack_bb <= 6:
            return max(game.big_blind, min(amount, stack))

        risk_cap = max(game.big_blind, int(stack * self._ai_stack_risk_ratio(personality, intent)))
        pot_cap = max(game.big_blind, int(max(game.big_blind, snapshot["pot_amount"]) * (1.15 if intent == "value" else 0.72)))
        capped = min(amount, risk_cap, pot_cap, stack - game.big_blind)
        return max(game.big_blind, min(capped, stack))

    def _cap_ai_raise_amount(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        amount: int,
        personality: str,
        intent: str,
    ) -> int:
        stack = max(0, int(player_state["stack"]))
        to_call = max(0, snapshot["current_bet_amount"] - player_state["current_bet"])
        min_increment = max(game.big_blind, snapshot["current_bet_amount"])
        if stack <= to_call + min_increment:
            return 0

        stack_bb = stack / max(1, game.big_blind)
        if stack_bb <= 6:
            return max(min_increment, min(amount, stack - to_call))

        risk_cap = int(stack * self._ai_stack_risk_ratio(personality, intent))
        max_increment_by_risk = max(0, risk_cap - to_call)
        pot_cap = int(max(game.big_blind, snapshot["pot_amount"]) * (1.25 if intent == "value" else 0.8))
        capped = min(amount, max_increment_by_risk, pot_cap, stack - to_call - game.big_blind)
        if capped < min_increment:
            return 0
        return max(min_increment, capped)

    def _get_snapshot_legal_actions(self, player_state: dict, snapshot: dict) -> list[str]:
        if snapshot.get("action_seat_no") != player_state.get("seat_no"):
            return []
        if not self._can_player_act(player_state):
            return []

        to_call = max(0, snapshot["current_bet_amount"] - player_state["current_bet"])
        big_blind = max(1, int(snapshot.get("big_blind") or 1))
        if to_call == 0:
            if player_state["stack"] <= 0:
                return ["check"]
            min_increment = max(big_blind, int(snapshot["current_bet_amount"] or 0))
            if snapshot["current_bet_amount"] > 0:
                actions = ["check", "all_in"]
                if player_state["stack"] > min_increment:
                    actions.insert(1, "raise")
                return actions
            return ["check", "bet", "all_in"]

        legal = ["call", "fold"]
        min_increment = max(big_blind, int(snapshot["current_bet_amount"] or 0))
        if player_state["stack"] > to_call + min_increment:
            legal.append("raise")
        if player_state["stack"] > to_call:
            legal.append("all_in")
        return legal

    def _get_ai_decision_actions(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        ai_character: AICharacter | None,
    ) -> list[str]:
        legal_actions = self._get_snapshot_legal_actions(player_state, snapshot)
        if "all_in" in legal_actions and not self._should_ai_consider_all_in(game, player_state, snapshot, ai_character):
            legal_actions = [action for action in legal_actions if action != "all_in"]
        return legal_actions

    def _should_ai_consider_all_in(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        ai_character: AICharacter | None,
    ) -> bool:
        stack = max(0, int(player_state["stack"]))
        if stack <= 0:
            return False

        context = self._evaluate_ai_hand_context(game, player_state, snapshot)
        equity = float(context["equity"])
        nut_score = float(context["nut_score"])
        current_rank = int(context["current_rank"])
        to_call = max(0, snapshot["current_bet_amount"] - player_state["current_bet"])
        stack_bb = stack / max(1, game.big_blind)
        pot_ratio = stack / max(1, snapshot["pot_amount"])
        personality = str((ai_character.strategy_profile if ai_character else {}).get("personality", "tight_aggressive"))
        phase = snapshot["phase"]

        if phase == "preflop":
            if stack_bb > 8 and to_call < stack * 0.6:
                return False
            if stack_bb <= 4 and equity >= 0.74:
                return True
            if stack_bb <= 3 and equity >= 0.66:
                return True
            if to_call >= stack * 0.75 and equity >= 0.78:
                return True
            if personality == "maniac" and stack_bb <= 3 and equity >= 0.62:
                return True
            return False

        if stack_bb > 18 and pot_ratio > 1.6:
            return False
        if current_rank >= 6 and equity >= 0.88:
            return True
        if nut_score >= 0.95 and equity >= 0.84 and pot_ratio <= 1.4:
            return True
        if stack_bb <= 5 and equity >= 0.72:
            return True
        if to_call >= stack * 0.7 and equity >= 0.76:
            return True
        if personality == "maniac" and stack_bb <= 4 and equity >= 0.68:
            return True
        if phase == "river" and equity >= 0.84 and pot_ratio <= 1.2:
            return True
        return False

    def _suggest_bet_amount(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        aggression: float,
        *,
        big_hand: bool,
    ) -> int:
        pot = max(game.big_blind, snapshot["pot_amount"])
        ratio = 0.75 if big_hand else 0.4
        ratio *= max(0.7, min(1.6, aggression))
        amount = int(max(game.big_blind, pot * ratio))
        return max(game.big_blind, min(amount, player_state["stack"]))

    def _suggest_raise_amount(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        strength: float,
        aggression: float,
    ) -> int:
        to_call = max(0, snapshot["current_bet_amount"] - player_state["current_bet"])
        min_increment = max(game.big_blind, snapshot["current_bet_amount"])
        extra = int(min_increment * max(1.0, aggression) * (0.7 + strength))
        target_increment = max(min_increment, extra)
        max_increment = max(0, player_state["stack"] - to_call)
        if max_increment <= 0:
            return 0
        return max(min_increment, min(target_increment, max_increment))

    def _build_lmstudio_prompts(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        ai_character: AICharacter | None,
        legal_actions: list[str],
    ) -> tuple[str, str]:
        profile = ai_character.strategy_profile if ai_character else {}
        speech_style = ai_character.speech_style if ai_character else {}
        estimated_strength = round(
            self._estimate_hand_strength(player_state["hole_cards"], snapshot["board_cards"]),
            3,
        )
        to_call = max(0, snapshot["current_bet_amount"] - player_state["current_bet"])
        opponents = []
        for seat in snapshot["players_order"]:
            if seat == player_state["seat_no"]:
                continue
            other = snapshot["players"][str(seat)]
            opponents.append(
                {
                    "seat_no": seat,
                    "display_name": other.get("display_name"),
                    "stack": other.get("stack"),
                    "current_bet": other.get("current_bet"),
                    "is_folded": other.get("is_folded"),
                    "is_all_in": other.get("is_all_in"),
                }
            )

        system_prompt = (
            "You are a Texas Hold'em AI decision engine for NPC opponents.\n"
            "You must roleplay the assigned character's personality and betting style, not a generic safe poker bot.\n"
            "Do not default to call/check unless the game state and persona both support it.\n"
            "Aggressive personas should bet or raise when their hand strength and position justify pressure.\n"
            "Passive personas may still fold weak hands instead of calling everything.\n"
            "All-in is rare and should only be chosen with short stacks, near-nut strength, or forced commitment.\n"
            "Return exactly one JSON object and nothing else.\n"
            "JSON schema:\n"
            "{\"action\":\"fold|check|call|bet|raise|all_in\",\"amount\":0,\"reason\":\"<=80 chars\"}\n"
            "Rules:\n"
            "- action must be one of the legal_actions provided by the user.\n"
            "- action must never be empty.\n"
            "- For fold/check/call/all_in, amount must be 0.\n"
            "- For bet, amount is the exact chips to wager now.\n"
            "- For raise, amount is only the raise increment above current_bet_amount.\n"
            "- If amount is greater than 0, action must be bet or raise.\n"
            "- Keep reason short and concrete.\n"
        )

        persona_summary = self._summarize_ai_persona(ai_character, profile, speech_style)
        strategic_bias = self._build_persona_strategy_hint(profile, ai_character.difficulty if ai_character else 5)
        user_payload = {
            "character": {
                "name": ai_character.name if ai_character else player_state.get("display_name"),
                "persona_summary": persona_summary,
                "personality_tags": ai_character.personality_tags if ai_character else [],
                "strategy_profile": profile,
                "speech_style_keys": sorted(speech_style.keys()) if isinstance(speech_style, dict) else [],
                "difficulty": ai_character.difficulty if ai_character else 5,
                "strategic_bias": strategic_bias,
            },
            "table_state": {
                "phase": snapshot["phase"],
                "pot_amount": snapshot["pot_amount"],
                "current_bet_amount": snapshot["current_bet_amount"],
                "to_call": to_call,
                "big_blind": game.big_blind,
                "small_blind": game.small_blind,
                "board_cards": snapshot["board_cards"],
                "remaining_players": [
                    seat for seat in snapshot["players_order"]
                    if not snapshot["players"][str(seat)]["is_folded"]
                ],
            },
            "self_state": {
                "seat_no": player_state["seat_no"],
                "hole_cards": player_state["hole_cards"],
                "stack": player_state["stack"],
                "current_bet": player_state["current_bet"],
                "estimated_hand_strength": estimated_strength,
            },
            "opponents": opponents,
            "legal_actions": legal_actions,
            "action_style_guidance": {
                "preflop": "strong pairs and high broadway hands can pressure; trash hands should often fold facing real cost",
                "postflop": "made hands and strong draws can apply pressure; weak bluff-catchers should not mindlessly call",
                "persona_priority": "let the character style show through in bet sizing and aggression choice",
            },
            "examples": [
                {"action": "raise", "amount": game.big_blind * 2, "reason": "强牌，激进施压"},
                {"action": "fold", "amount": 0, "reason": "弱牌，不值跟注"},
            ],
        }
        user_prompt = json.dumps(user_payload, ensure_ascii=False)
        return system_prompt, user_prompt

    def _summarize_ai_persona(
        self,
        ai_character: AICharacter | None,
        profile: dict[str, Any],
        speech_style: dict[str, Any],
    ) -> str:
        if ai_character is None:
            return "A poker AI with visible table personality."

        parts = [f"角色名: {ai_character.name}"]
        if ai_character.title:
            parts.append(f"称号: {ai_character.title}")
        if ai_character.description:
            parts.append(f"简介: {ai_character.description[:120]}")
        if ai_character.personality_tags:
            parts.append(f"性格标签: {', '.join(str(tag) for tag in ai_character.personality_tags[:5])}")
        if profile.get("personality"):
            parts.append(f"打法原型: {profile['personality']}")
        if speech_style:
            parts.append("说话风格存在明显角色口吻")
        return "；".join(parts)

    def _build_persona_strategy_hint(self, profile: dict[str, Any], difficulty: int) -> str:
        personality = str(profile.get("personality", "tight_aggressive"))
        aggression = float(profile.get("aggression_factor", 1.0) or 1.0)
        bluff_frequency = float(profile.get("bluff_frequency", 0.1) or 0.1)

        hints = [f"原型={personality}", f"侵略性={aggression:.2f}", f"诈唬频率={bluff_frequency:.2f}", f"难度={difficulty}"]
        if personality in {"loose_aggressive", "maniac"}:
            hints.append("可接受更高频率的主动下注和再加注")
        elif personality in {"tight_aggressive", "tagger", "rock"}:
            hints.append("精选起手牌，但一旦确认优势应主动施压")
        elif personality in {"loose_passive", "calling_station"}:
            hints.append("整体偏被动，但不能无脑跟注烂牌")
        return "；".join(hints)

    def _parse_lmstudio_json(self, content: str) -> dict[str, Any] | None:
        if not content:
            return None
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", content, re.DOTALL)
            if not match:
                return None
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                return None

    def _sanitize_ai_decision(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        ai_character: AICharacter | None,
        action: str,
        amount: int,
        legal_actions: list[str],
        reason: str,
    ) -> tuple[str, int, str]:
        safe_reason = reason[:300] if reason else ""
        if action not in legal_actions:
            repaired = self._repair_invalid_llm_action(
                game,
                player_state,
                snapshot,
                action,
                amount,
                legal_actions,
                safe_reason,
            )
            if repaired is not None:
                return repaired

            fallback_action, fallback_amount, fallback_reason = self._decide_ai_action_with_rules(
                game,
                player_state,
                snapshot,
                None,
                legal_actions,
            )
            return fallback_action, fallback_amount, f"LLM invalid action. {fallback_reason}"

        if action == "all_in" and not self._should_ai_consider_all_in(game, player_state, snapshot, ai_character):
            fallback_action, fallback_amount, fallback_reason = self._decide_ai_action_with_rules(
                game,
                player_state,
                snapshot,
                ai_character,
                [item for item in legal_actions if item != "all_in"],
            )
            return fallback_action, fallback_amount, f"LLM all-in constrained. {fallback_reason}"

        if action in {"check", "call", "fold", "all_in"}:
            return action, 0, safe_reason
        if action == "bet":
            sanitized = max(game.big_blind, min(amount, player_state["stack"]))
            return action, sanitized, safe_reason

        to_call = max(0, snapshot["current_bet_amount"] - player_state["current_bet"])
        max_increment = max(0, player_state["stack"] - to_call)
        min_increment = max(game.big_blind, snapshot["current_bet_amount"])
        if max_increment <= 0:
            return "call", 0, "Raise size invalid, converted to call."
        sanitized = max(min_increment, min(amount, max_increment))
        return action, sanitized, safe_reason

    def _normalize_llm_action(self, action: str) -> str:
        normalized = action.strip().lower().replace("-", "_").replace(" ", "_")
        alias_map = {
            "check": "check",
            "call": "call",
            "fold": "fold",
            "bet": "bet",
            "raise": "raise",
            "all_in": "all_in",
            "allin": "all_in",
            "jam": "all_in",
            "shove": "all_in",
            "过牌": "check",
            "看牌": "check",
            "跟注": "call",
            "跟": "call",
            "弃牌": "fold",
            "弃": "fold",
            "下注": "bet",
            "加注": "raise",
            "全下": "all_in",
            "梭哈": "all_in",
        }
        return alias_map.get(normalized, normalized)

    def _repair_invalid_llm_action(
        self,
        game: Game,
        player_state: dict,
        snapshot: dict,
        action: str,
        amount: int,
        legal_actions: list[str],
        reason: str,
    ) -> tuple[str, int, str] | None:
        to_call = max(0, snapshot["current_bet_amount"] - player_state["current_bet"])
        strength = self._estimate_hand_strength(player_state["hole_cards"], snapshot["board_cards"])
        reason_lower = reason.lower()
        cautious_continue_signals = ["观望", "继续", "看看", "谨慎", "wait", "careful", "更多信息", "先看", "先跟"]
        fold_signals = ["弃牌", "fold", "不跟", "不值得", "撤退"]
        pressure_signals = ["施压", "激进", "加注", "下注", "主动", "压迫", "pressure", "aggressive", "raise", "bet"]

        if not any(keyword in reason_lower for keyword in fold_signals):
            if "raise" in legal_actions and (amount > 0 or any(keyword in reason_lower for keyword in pressure_signals)):
                min_increment = max(game.big_blind, snapshot["current_bet_amount"])
                max_increment = max(0, player_state["stack"] - to_call)
                if max_increment > 0:
                    proposed = amount if amount > 0 else self._suggest_raise_amount(game, player_state, snapshot, strength, 1.0)
                    sanitized = max(min_increment, min(proposed, max_increment))
                    return "raise", sanitized, "LLM invalid action repaired to raise based on amount/pressure intent."
            if "bet" in legal_actions and (amount > 0 or any(keyword in reason_lower for keyword in pressure_signals)):
                proposed = amount if amount > 0 else self._suggest_bet_amount(game, player_state, snapshot, 1.0, big_hand=strength >= 0.55)
                sanitized = max(game.big_blind, min(proposed, player_state["stack"]))
                return "bet", sanitized, "LLM invalid action repaired to bet based on amount/pressure intent."

        if action == "check":
            if "call" in legal_actions:
                if any(keyword in reason_lower for keyword in cautious_continue_signals):
                    return "call", 0, "LLM check repaired to call based on explicit continue intent."
                if to_call <= max(game.big_blind * 2, int(snapshot["pot_amount"] * 0.2)) and strength >= 0.32:
                    return "call", 0, "LLM check repaired to call in cheap continue spot."
                if any(keyword in reason_lower for keyword in fold_signals) and "fold" in legal_actions:
                    return "fold", 0, "LLM check repaired to fold based on explicit fold intent."
                if "fold" in legal_actions and "call" not in legal_actions:
                    return "fold", 0, "LLM check repaired to fold when check is illegal."
                return "call", 0, "LLM check repaired to call."
            if "fold" in legal_actions:
                return "fold", 0, "LLM check repaired to fold."

        if any(keyword in reason_lower for keyword in fold_signals):
            if "fold" in legal_actions:
                return "fold", 0, "LLM intent preserved as fold."

        if any(keyword in reason_lower for keyword in cautious_continue_signals):
            if "call" in legal_actions:
                return "call", 0, "LLM intent preserved as cautious call."
            if "check" in legal_actions:
                return "check", 0, "LLM intent preserved as check."

        if action == "all_in" and "raise" in legal_actions:
            amount = self._suggest_raise_amount(game, player_state, snapshot, strength, 1.0)
            return "raise", amount, "LLM all-in repaired to capped raise."

        return None

    def _apply_action_to_snapshot(self, snapshot: dict, seat_no: int, action: str, amount: int) -> None:
        if snapshot.get("phase") == "settled":
            raise ValueError("Hand is already settled")

        players = snapshot["players"]
        player = players[str(seat_no)]
        if snapshot.get("action_seat_no") != seat_no:
            raise ValueError("It is not this seat's turn")
        if not self._can_player_act(player):
            raise ValueError("This player cannot act")

        to_call = max(0, snapshot["current_bet_amount"] - player["current_bet"])
        big_blind = max(1, int(snapshot.get("big_blind") or 1))

        def remove_from_pending() -> None:
            snapshot["pending_seats"] = [pending for pending in snapshot.get("pending_seats", []) if pending != seat_no]

        def reset_pending_after_raise() -> None:
            order = snapshot["players_order"]
            next_seat = self._seat_after(order, seat_no)
            new_pending = [
                other_seat for other_seat in self._ordered_from(order, next_seat)
                if other_seat != seat_no and self._can_player_act(players[str(other_seat)]) and self._is_player_available(players[str(other_seat)])
            ]
            snapshot["pending_seats"] = new_pending

        if action == "fold":
            player["is_folded"] = True
            remove_from_pending()
        elif action == "check":
            if to_call != 0:
                raise ValueError("Cannot check when facing a bet")
            remove_from_pending()
        elif action == "call":
            if to_call <= 0:
                raise ValueError("Nothing to call")
            call_amount = min(to_call, player["stack"])
            player["stack"] -= call_amount
            player["current_bet"] += call_amount
            player["total_bet"] += call_amount
            snapshot["pot_amount"] += call_amount
            if player["stack"] == 0:
                player["is_all_in"] = True
            remove_from_pending()
        elif action == "bet":
            if snapshot["current_bet_amount"] != 0:
                raise ValueError("Cannot bet after a bet has been made")
            if amount <= 0:
                raise ValueError("Bet amount must be greater than 0")
            min_bet = min(big_blind, player["stack"])
            if amount < min_bet:
                raise ValueError(f"Bet must be at least {min_bet}")
            wager = min(amount, player["stack"])
            player["stack"] -= wager
            player["current_bet"] += wager
            player["total_bet"] += wager
            snapshot["pot_amount"] += wager
            snapshot["current_bet_amount"] = player["current_bet"]
            if player["stack"] == 0:
                player["is_all_in"] = True
            reset_pending_after_raise()
        elif action == "raise":
            if snapshot["current_bet_amount"] <= 0:
                raise ValueError("Cannot raise when there is nothing to call")
            if amount <= 0:
                raise ValueError("Raise amount must be greater than 0")
            min_increment = max(big_blind, int(snapshot["current_bet_amount"]))
            max_increment = max(0, player["stack"] - to_call)
            if max_increment < min_increment:
                raise ValueError("Not enough chips for a legal raise; call or all-in instead")
            if amount < min_increment:
                raise ValueError(f"Raise must be at least {min_increment}")
            total_target = snapshot["current_bet_amount"] + amount
            required = total_target - player["current_bet"]
            if required <= to_call:
                raise ValueError("Raise must increase the current bet")
            contribution = min(required, player["stack"])
            player["stack"] -= contribution
            player["current_bet"] += contribution
            player["total_bet"] += contribution
            snapshot["pot_amount"] += contribution
            if player["current_bet"] > snapshot["current_bet_amount"]:
                snapshot["current_bet_amount"] = player["current_bet"]
                reset_pending_after_raise()
            else:
                remove_from_pending()
            if player["stack"] == 0:
                player["is_all_in"] = True
        elif action == "all_in":
            if player["stack"] <= 0:
                raise ValueError("No chips left to go all in")
            contribution = player["stack"]
            player["stack"] = 0
            player["current_bet"] += contribution
            player["total_bet"] += contribution
            player["is_all_in"] = True
            snapshot["pot_amount"] += contribution
            if player["current_bet"] > snapshot["current_bet_amount"]:
                snapshot["current_bet_amount"] = player["current_bet"]
                reset_pending_after_raise()
            else:
                remove_from_pending()
        else:
            raise ValueError("Unsupported action")

        self._advance_snapshot(snapshot)

    def _advance_snapshot(self, snapshot: dict) -> None:
        active_seats = [
            seat for seat in snapshot["players_order"]
            if self._is_player_available(snapshot["players"][str(seat)])
        ]
        if len(active_seats) <= 1:
            self._settle_single_winner(snapshot, active_seats[0] if active_seats else None)
            return

        if not snapshot.get("pending_seats"):
            self._advance_street(snapshot)
            return

        next_seat = next(
            (
                seat for seat in snapshot["pending_seats"]
                if self._can_player_act(snapshot["players"][str(seat)])
            ),
            None
        )
        snapshot["pending_seats"] = [
            seat for seat in snapshot["pending_seats"]
            if self._can_player_act(snapshot["players"][str(seat)])
        ]

        if next_seat is None:
            self._advance_street(snapshot)
            return

        snapshot["action_seat_no"] = next_seat

    def _advance_street(self, snapshot: dict) -> None:
        for player in snapshot["players"].values():
            player["current_bet"] = 0

        snapshot["current_bet_amount"] = 0
        snapshot["pending_seats"] = []
        snapshot["action_seat_no"] = None

        phase = snapshot["phase"]
        deck = snapshot["deck"]

        if phase == "preflop":
            snapshot["phase"] = "flop"
            snapshot["burn_cards"].append(deck.pop())
            snapshot["board_cards"].extend([deck.pop(), deck.pop(), deck.pop()])
        elif phase == "flop":
            snapshot["phase"] = "turn"
            snapshot["burn_cards"].append(deck.pop())
            snapshot["board_cards"].append(deck.pop())
        elif phase == "turn":
            snapshot["phase"] = "river"
            snapshot["burn_cards"].append(deck.pop())
            snapshot["board_cards"].append(deck.pop())
        elif phase == "river":
            self._do_showdown(snapshot)
            return
        else:
            return

        dealer_seat = snapshot["dealer_seat_no"]
        first_actor = self._seat_after(snapshot["players_order"], dealer_seat)
        pending = [
            seat for seat in self._ordered_from(snapshot["players_order"], first_actor)
            if self._can_player_act(snapshot["players"][str(seat)]) and self._is_player_available(snapshot["players"][str(seat)])
        ]

        if not pending:
            self._advance_street(snapshot)
            return

        snapshot["pending_seats"] = pending
        snapshot["action_seat_no"] = pending[0]

    def _settle_single_winner(self, snapshot: dict, winner_seat: int | None) -> None:
        snapshot["winner_seat_nos"] = [winner_seat] if winner_seat is not None else []

        for seat in snapshot["players_order"]:
            player = snapshot["players"][str(seat)]
            if winner_seat is not None and seat == winner_seat:
                player["stack"] += snapshot["pot_amount"]
                player["profit_amount"] = snapshot["pot_amount"] - player["total_bet"]
                player["result"] = "winner"
                player["is_winner"] = True
            else:
                player["profit_amount"] = -player["total_bet"]
                player["result"] = "lose"
                player["is_winner"] = False

        snapshot["phase"] = "settled"
        snapshot["action_seat_no"] = None
        snapshot["pending_seats"] = []
        snapshot["winning_hand_name"] = "FOLD_WIN"

    def _do_showdown(self, snapshot: dict) -> None:
        contenders = [
            seat for seat in snapshot["players_order"]
            if not snapshot["players"][str(seat)]["is_folded"]
        ]
        board_cards = self._card_objects(snapshot["board_cards"])

        hand_scores: dict[int, tuple[int, List[int]]] = {}
        for seat in contenders:
            player = snapshot["players"][str(seat)]
            score = evaluate_hand(self._card_objects(player["hole_cards"]), board_cards)
            hand_scores[seat] = score
            player["showdown_cards"] = player["hole_cards"]
            player["hand_rank_name"] = HAND_RANK_NAMES.get(score[0], "UNKNOWN")
            player["hand_score_rank"] = score[0]
            player["hand_score_kickers"] = score[1]

        contributions = {
            seat: snapshot["players"][str(seat)]["total_bet"]
            for seat in snapshot["players_order"]
        }
        thresholds = sorted({amount for amount in contributions.values() if amount > 0})
        previous = 0
        seat_order = snapshot["players_order"]
        winners_accumulated: dict[int, int] = {seat: 0 for seat in seat_order}

        for threshold in thresholds:
            contributing = [seat for seat, total in contributions.items() if total >= threshold]
            pot_layer = (threshold - previous) * len(contributing)
            eligible = [seat for seat in contenders if contributions[seat] >= threshold]
            if pot_layer <= 0 or not eligible:
                previous = threshold
                continue

            best_score = None
            layer_winners: list[int] = []
            for seat in eligible:
                score = hand_scores[seat]
                if best_score is None or self._compare_scores(score, best_score) > 0:
                    best_score = score
                    layer_winners = [seat]
                elif self._compare_scores(score, best_score) == 0:
                    layer_winners.append(seat)

            share = pot_layer // len(layer_winners)
            remainder = pot_layer % len(layer_winners)
            ordered_winners = sorted(layer_winners, key=lambda seat: seat_order.index(seat))
            for idx, seat in enumerate(ordered_winners):
                winners_accumulated[seat] += share + (1 if idx < remainder else 0)
            previous = threshold

        snapshot["winner_seat_nos"] = [seat for seat, chips in winners_accumulated.items() if chips > 0]
        snapshot["winning_hand_name"] = (
            snapshot["players"][str(snapshot["winner_seat_nos"][0])]["hand_rank_name"]
            if snapshot["winner_seat_nos"] else None
        )

        for seat in seat_order:
            player = snapshot["players"][str(seat)]
            gain = winners_accumulated.get(seat, 0)
            player["stack"] += gain
            player["profit_amount"] = gain - player["total_bet"]
            player["result"] = "winner" if gain > 0 else "lose"
            player["is_winner"] = gain > 0

        snapshot["phase"] = "settled"
        snapshot["action_seat_no"] = None
        snapshot["pending_seats"] = []

    async def _sync_snapshot_to_db(self, game: Game, snapshot: dict) -> None:
        game.phase = snapshot["phase"]
        game.board_cards = list(snapshot["board_cards"])
        game.burn_cards = list(snapshot["burn_cards"])
        game.pot_amount = snapshot["pot_amount"]
        game.main_pot_amount = snapshot["pot_amount"]
        game.side_pots = []
        game.current_bet_amount = snapshot["current_bet_amount"]
        game.action_seat_no = snapshot["action_seat_no"]
        game.action_deadline_at = self._calculate_action_deadline(snapshot)
        game.state_snapshot = copy.deepcopy(snapshot)
        flag_modified(game, "state_snapshot")

        if snapshot["phase"] == "settled":
            game.status = "finished"
            game.ended_at = self._utc_now()

            room_stmt = select(Room).where(Room.id == game.room_id)
            room_result = await self.db.execute(room_stmt)
            room = room_result.scalar_one_or_none()
            if room is not None:
                room.status = "waiting"
                room.current_game_id = None

            room_players_stmt = select(RoomPlayer).where(
                and_(
                    RoomPlayer.room_id == game.room_id,
                    RoomPlayer.status == "active"
                )
            )
            room_players_result = await self.db.execute(room_players_stmt)
            room_players = list(room_players_result.scalars().all())
            battle_ended = bool(snapshot.get("battle_ended", False))
            battle_ended_by_score = any(
                int(snapshot["players"].get(str(room_player.seat_no), {}).get("stack", room_player.current_stack)) <= 0
                for room_player in room_players
            )
            if battle_ended_by_score:
                battle_ended = True
                snapshot["battle_ended"] = True
                snapshot["battle_end_reason"] = "有玩家分数归零，对战已结算。"
                game.state_snapshot = copy.deepcopy(snapshot)
                flag_modified(game, "state_snapshot")

            for room_player in room_players:
                final_stack = int(snapshot["players"].get(str(room_player.seat_no), {}).get("stack", room_player.current_stack))
                room_player.current_stack = room.initial_stack if battle_ended and room is not None else final_stack
                room_player.is_ready = room_player.ai_character_id is not None and room_player.current_stack >= game.big_blind
                if battle_ended:
                    room_player.is_ready = False

            await self._write_game_results(game, snapshot)

            if room is not None:
                from app.services.room import RoomService

                room_service = RoomService(self.db)
                room_with_players = await room_service.get_room_with_players(room.id)
                if room_with_players is not None:
                    await room_service.activate_pending_players(room_with_players)
                    room = room_with_players
                    room_players = [
                        room_player for room_player in room.players
                        if room_player.status == "active"
                    ]
                active_players = [
                    room_player for room_player in room_players
                    if room_player.status == "active"
                ]
                remaining_humans = [
                    room_player for room_player in active_players
                    if room_player.user_id is not None
                ]
                if remaining_humans and (room.owner_user_id not in {player.user_id for player in remaining_humans}):
                    next_owner = sorted(remaining_humans, key=lambda player: player.seat_no)[0]
                    next_owner.is_owner = True
                    next_owner.is_ready = True
                    room.owner_user_id = next_owner.user_id
                if not remaining_humans:
                    room.status = "closed"
                    room.closed_at = self._utc_now()
                    room.current_game_id = None
                    for room_player in active_players:
                        room_player.status = "left"
                        room_player.left_at = self._utc_now()
                        room_player.is_ready = False
                        room_player.is_owner = False
                    await manager.send_room_closed(
                        self._snapshot_user_ids(snapshot),
                        self._build_room_closed_payload(room, snapshot, "筹码不足，房间已自动结算并解散。"),
                    )

        for db_player in game.players:
            state = snapshot["players"][str(db_player.seat_no)]
            db_player.hole_cards = state["hole_cards"]
            db_player.display_name = state["display_name"]
            db_player.stack = state["stack"]
            db_player.current_bet = state["current_bet"]
            db_player.total_bet = state["total_bet"]
            db_player.is_connected = True
            db_player.stack_after = state["stack"]
            db_player.current_round_bet = state["current_bet"]
            db_player.total_bet_amount = state["total_bet"]
            db_player.is_folded = state["is_folded"]
            db_player.is_all_in = state["is_all_in"]
            db_player.showdown_cards = state["showdown_cards"]
            db_player.hand_rank = state["hand_rank_name"]
            db_player.hand_score = state["hand_score_rank"]
            db_player.result = state["result"]
            db_player.profit_amount = state["profit_amount"]

        await self.db.commit()
        await self.db.refresh(game)

    def _snapshot_user_ids(self, snapshot: dict) -> list[int]:
        user_ids: list[int] = []
        for player in snapshot.get("players", {}).values():
            user_id = player.get("user_id")
            if user_id is not None:
                user_ids.append(int(user_id))
        return user_ids

    def _build_room_closed_payload(self, room: Room, snapshot: dict, reason: str) -> dict:
        players = []
        player_states = [
            snapshot["players"][str(seat)]
            for seat in snapshot.get("players_order", [])
            if str(seat) in snapshot.get("players", {})
        ]
        ranked_states = sorted(
            player_states,
            key=lambda state: (state.get("profit_amount", 0), state.get("stack", 0)),
            reverse=True,
        )
        rank_map = {state["seat_no"]: index + 1 for index, state in enumerate(ranked_states)}
        for seat in snapshot.get("players_order", []):
            if str(seat) not in snapshot.get("players", {}):
                continue
            state = snapshot["players"][str(seat)]
            total_bet = int(state.get("total_bet", 0) or 0)
            final_stack = int(state.get("stack", 0) or 0)
            profit = int(state.get("profit_amount", 0) or 0)
            players.append({
                "seat_no": seat,
                "display_name": state.get("display_name", f"Seat {seat + 1}"),
                "user_id": state.get("user_id"),
                "ai_character_id": state.get("ai_character_id"),
                "is_ai": state.get("ai_character_id") is not None,
                "hole_cards": state.get("hole_cards") or state.get("showdown_cards") or [],
                "hand_rank_name": state.get("hand_rank_name"),
                "result": state.get("result"),
                "is_winner": bool(state.get("is_winner", False)),
                "rank_place": rank_map.get(seat),
                "total_bet": total_bet,
                "profit_amount": profit,
                "final_stack": final_stack,
            })

        return {
            "room_id": room.id,
            "room_name": room.name,
            "reason": reason,
            "board_cards": snapshot.get("board_cards", []),
            "winning_hand_name": snapshot.get("winning_hand_name"),
            "winner_seat_nos": snapshot.get("winner_seat_nos", []),
            "players": players,
        }

    async def _write_game_results(self, game: Game, snapshot: dict) -> None:
        await self.db.execute(delete(GameResult).where(GameResult.game_id == game.id))

        player_states = [snapshot["players"][str(seat)] for seat in snapshot["players_order"]]
        sorted_players = sorted(
            player_states,
            key=lambda state: (state.get("profit_amount", 0), state.get("stack", 0)),
            reverse=True,
        )
        place_map = {state["seat_no"]: index + 1 for index, state in enumerate(sorted_players)}

        for state in player_states:
            profit = int(state.get("profit_amount", 0))
            rating_change = 15 if state.get("is_winner") else -5
            hand_rank_value = state.get("hand_score_rank") or 0
            result = GameResult(
                game_id=game.id,
                seat_no=state["seat_no"],
                final_stack=int(state.get("stack", 0)),
                is_winner=bool(state.get("is_winner", False)),
                hand_rank=hand_rank_value,
                hand_name=state.get("hand_rank_name"),
                user_id=state.get("user_id"),
                ai_character_id=state.get("ai_character_id"),
                rank_place=place_map[state["seat_no"]],
                win_chips=max(profit, 0),
                lose_chips=abs(min(profit, 0)),
                rating_change=rating_change,
                settlement_detail={
                    "hand_rank_name": state.get("hand_rank_name"),
                    "showdown_cards": state.get("showdown_cards", []),
                    "result": state.get("result"),
                    "winning_hand_name": snapshot.get("winning_hand_name"),
                },
            )
            self.db.add(result)
        await self.db.flush()
        await rebuild_ai_character_stats(self.db)

    async def get_player_game_state(self, game_id: int, seat_no: int) -> Optional[Dict]:
        response = await self.build_game_state_response(game_id)
        player = next((player for player in response.players if player.seat_no == seat_no), None)
        if player is None:
            return None
        return {
            "game_id": response.id,
            "phase": response.phase,
            "pot_amount": response.pot_amount,
            "board_cards": response.board_cards,
            "player": {
                "seat_no": player.seat_no,
                "hole_cards": player.hole_cards,
                "stack": player.stack,
                "current_bet": player.current_bet,
                "is_folded": player.is_folded,
                "is_all_in": player.is_all_in,
            }
        }

    async def update_game_state(
        self,
        game_id: int,
        phase: str,
        pot_amount: int,
        board_cards: List[str]
    ) -> Optional[Game]:
        stmt = (
            update(Game)
            .where(Game.id == game_id)
            .values(
                phase=phase,
                pot_amount=pot_amount,
                board_cards=board_cards
            )
        )
        await self.db.execute(stmt)
        await self.db.commit()
        return await self.get_game_by_id(game_id)

    async def update_player_state(
        self,
        game_id: int,
        seat_no: int,
        stack: int,
        current_bet: int = 0,
        is_folded: bool = False,
        is_all_in: bool = False
    ) -> bool:
        stmt = (
            update(GamePlayer)
            .where(
                and_(
                    GamePlayer.game_id == game_id,
                    GamePlayer.seat_no == seat_no
                )
            )
            .values(
                stack_after=stack,
                current_round_bet=current_bet,
                is_folded=is_folded,
                is_all_in=is_all_in
            )
        )
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount > 0

    async def force_settle_and_close_room(self, room_id: int, reason: str) -> dict:
        """Force the active hand to showdown, build settlement payload, and close the room."""
        room = await self.db.get(Room, room_id)
        if room is None:
            raise ValueError("Room not found")

        game = await self.get_active_game_for_room(room_id)
        if game is None and room.current_game_id is not None:
            maybe_game = await self.get_game_with_players(room.current_game_id)
            if maybe_game is not None:
                game = maybe_game

        if game is None:
            payload = {
                "room_id": room.id,
                "room_name": room.name,
                "reason": reason,
                "board_cards": [],
                "winning_hand_name": None,
                "winner_seat_nos": [],
                "players": [],
            }
        else:
            snapshot = self._compose_live_snapshot(game)
            if snapshot.get("phase") != "settled":
                active_seats = [
                    seat for seat in snapshot["players_order"]
                    if self._is_player_available(snapshot["players"][str(seat)])
                ]
                if len(active_seats) <= 1:
                    self._settle_single_winner(snapshot, active_seats[0] if active_seats else None)
                else:
                    deck = snapshot.get("deck", [])
                    while len(snapshot.get("board_cards", [])) < 5 and deck:
                        if deck:
                            snapshot.setdefault("burn_cards", []).append(deck.pop())
                        if deck:
                            snapshot.setdefault("board_cards", []).append(deck.pop())
                    snapshot["phase"] = "river"
                    self._do_showdown(snapshot)
                await self._sync_snapshot_to_db(game, snapshot)
                room = await self.db.get(Room, room_id) or room
            payload = self._build_room_closed_payload(room, snapshot, reason)

        await self.db.refresh(room)
        room.status = "closed"
        room.closed_at = datetime.utcnow()
        room.current_game_id = None
        players_stmt = select(RoomPlayer).where(RoomPlayer.room_id == room_id)
        players = (await self.db.execute(players_stmt)).scalars().all()
        for player in players:
            player.status = "left"
            player.left_at = player.left_at or datetime.utcnow()
            player.is_ready = False
            player.is_owner = False
        await self.db.commit()
        return payload

    async def force_settle_room(self, room_id: int, reason: str) -> Game:
        """Force-settle the active hand and keep the room in waiting state."""
        room = await self.db.get(Room, room_id)
        if room is None:
            raise ValueError("Room not found")

        game = await self.get_active_game_for_room(room_id)
        if game is None and room.current_game_id is not None:
            maybe_game = await self.get_game_with_players(room.current_game_id)
            if maybe_game is not None:
                game = maybe_game
        if game is None:
            raise ValueError("No active game to settle")

        snapshot = self._compose_live_snapshot(game)
        if snapshot.get("phase") != "settled":
            active_seats = [
                seat for seat in snapshot["players_order"]
                if self._is_player_available(snapshot["players"][str(seat)])
            ]
            if len(active_seats) <= 1:
                self._settle_single_winner(snapshot, active_seats[0] if active_seats else None)
            else:
                deck = snapshot.get("deck", [])
                while len(snapshot.get("board_cards", [])) < 5 and deck:
                    if deck:
                        snapshot.setdefault("burn_cards", []).append(deck.pop())
                    if deck:
                        snapshot.setdefault("board_cards", []).append(deck.pop())
                snapshot["phase"] = "river"
                self._do_showdown(snapshot)

        snapshot["battle_ended"] = True
        snapshot["battle_end_reason"] = reason
        await self._sync_snapshot_to_db(game, snapshot)

        refreshed = await self.get_game_with_players(game.id)
        return refreshed or game

    async def set_player_cards(
        self,
        game_id: int,
        seat_no: int,
        hole_cards: List[str]
    ) -> bool:
        stmt = (
            update(GamePlayer)
            .where(
                and_(
                    GamePlayer.game_id == game_id,
                    GamePlayer.seat_no == seat_no
                )
            )
            .values(hole_cards=hole_cards)
        )
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount > 0


def schedule_game_timeout_watch(game_id: int, *, delay_seconds: float | None = None) -> None:
    existing = _GAME_TIMEOUT_TASKS.get(game_id)
    if existing is not None and not existing.done():
        existing.cancel()

    async def _runner() -> None:
        try:
            if delay_seconds is not None and delay_seconds > 0:
                await asyncio.sleep(delay_seconds)

            from app.db.session import async_session

            async with async_session() as db:
                service = GameService(db)
                game = await service.get_game_with_players(game_id)
                if game is None or game.status != "active":
                    return

                before_action_seat = game.action_seat_no
                progressed = await service._ensure_timeout_progress_for_game(game)
                if progressed.status != "active" and progressed.status != "finished":
                    return

                refreshed = await service.build_game_state_response(game_id, None, resolve_ai=False)
                if (
                    refreshed.action_seat_no != before_action_seat
                    or refreshed.status == "finished"
                    or (game.action_deadline_at is not None and game.action_deadline_at <= GameService._utc_now())
                ):
                    await manager.send_game_state_update(
                        refreshed.room_id,
                        refreshed.model_dump(),
                        action_seat_no=refreshed.action_seat_no,
                    )
                    if refreshed.status == "finished":
                        from app.services.room import RoomService

                        room_snapshot = await RoomService(db).build_room_detail_response(refreshed.room_id)
                        if room_snapshot is not None:
                            await manager.send_room_update(refreshed.room_id, room_snapshot.model_dump())
                        return

                latest_game = await service.get_game_by_id(game_id)
                if latest_game is None or latest_game.status != "active" or latest_game.action_deadline_at is None:
                    return

                remaining = (latest_game.action_deadline_at - GameService._utc_now()).total_seconds()
                if remaining <= 0:
                    schedule_game_timeout_watch(game_id, delay_seconds=0)
                else:
                    schedule_game_timeout_watch(game_id, delay_seconds=remaining + 0.05)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Game timeout watcher failed for game_id=%s", game_id)

    _GAME_TIMEOUT_TASKS[game_id] = asyncio.create_task(_runner())
