from __future__ import annotations

from collections import defaultdict

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.ai_character import AICharacter
from app.models.game import Game, GamePlayer, GameResult


BASE_RATING = 1200
BASE_CHIPS = 10000


def _profit_from_result(result: GameResult) -> int:
    return int((result.win_chips or 0) - (result.lose_chips or 0))


async def rebuild_ai_character_stats(db: AsyncSession) -> None:
    ais = list((await db.execute(select(AICharacter))).scalars().all())
    results = list((await db.execute(select(GameResult))).scalars().all())

    grouped: dict[int, list[GameResult]] = defaultdict(list)
    for result in results:
        if result.ai_character_id is not None:
            grouped[result.ai_character_id].append(result)

    for ai in ais:
        ai_results = grouped.get(ai.id, [])
        ai.rating = BASE_RATING + sum(item.rating_change or 0 for item in ai_results)
        ai.chips = BASE_CHIPS + sum(_profit_from_result(item) for item in ai_results)
        ai.total_games = len(ai_results)
        ai.wins = sum(1 for item in ai_results if item.rank_place == 1)


async def repair_finished_game_settlements(db: AsyncSession) -> int:
    games = list(
        (
            await db.execute(
                select(Game)
                .where(Game.status == "finished")
                .options(selectinload(Game.players))
                .order_by(Game.id.asc())
            )
        ).scalars().all()
    )
    results = list((await db.execute(select(GameResult))).scalars().all())
    results_by_game: dict[int, list[GameResult]] = defaultdict(list)
    for result in results:
        results_by_game[result.game_id].append(result)

    repaired_games = 0

    for game in games:
        if not game.players:
            continue

        snapshot = game.state_snapshot or {}
        winning_hand_name = snapshot.get("winning_hand_name")
        winner_seat_nos = list(snapshot.get("winner_seat_nos") or [])
        existing_results = results_by_game.get(game.id, [])
        players_by_seat = {player.seat_no: player for player in game.players}

        expected_profit: dict[int, int] = {}
        if winning_hand_name == "FOLD_WIN":
            winner_seat = winner_seat_nos[0] if winner_seat_nos else None
            for player in game.players:
                total_bet = int(player.total_bet_amount or player.total_bet or 0)
                expected_profit[player.seat_no] = game.pot_amount - total_bet if player.seat_no == winner_seat else -total_bet
        else:
            for player in game.players:
                expected_profit[player.seat_no] = int(player.profit_amount or 0)

        needs_repair = False
        if len(existing_results) != len(game.players):
            needs_repair = True
        elif sum(_profit_from_result(item) for item in existing_results) != 0:
            needs_repair = True
        else:
            for result in existing_results:
                if expected_profit.get(result.seat_no) != _profit_from_result(result):
                    needs_repair = True
                    break

        if not needs_repair:
            continue

        if winning_hand_name == "FOLD_WIN":
            for player in game.players:
                profit = expected_profit[player.seat_no]
                player.profit_amount = profit
                player.result = "winner" if profit > 0 else "lose"
                player.is_folded = False if profit > 0 else player.is_folded

        await db.execute(delete(GameResult).where(GameResult.game_id == game.id))

        ordered_players = sorted(
            game.players,
            key=lambda item: (expected_profit.get(item.seat_no, 0), int(item.stack_after or item.stack or 0)),
            reverse=True,
        )
        place_map = {player.seat_no: idx + 1 for idx, player in enumerate(ordered_players)}

        for player in game.players:
            profit = expected_profit[player.seat_no]
            db.add(
                GameResult(
                    game_id=game.id,
                    seat_no=player.seat_no,
                    final_stack=int(player.stack_after or player.stack or 0),
                    is_winner=profit > 0,
                    hand_rank=int(player.hand_score or 0),
                    hand_name=player.hand_rank,
                    user_id=player.user_id,
                    ai_character_id=player.ai_character_id,
                    rank_place=place_map[player.seat_no],
                    win_chips=max(profit, 0),
                    lose_chips=abs(min(profit, 0)),
                    rating_change=15 if profit > 0 else -5,
                    settlement_detail={
                        "hand_rank_name": player.hand_rank,
                        "showdown_cards": player.showdown_cards or [],
                        "result": "winner" if profit > 0 else "lose",
                        "winning_hand_name": winning_hand_name,
                    },
                )
            )

        repaired_games += 1

    if repaired_games:
        await rebuild_ai_character_stats(db)
        await db.commit()

    return repaired_games
