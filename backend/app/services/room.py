import secrets
import asyncio
from datetime import datetime, timedelta, timezone
from typing import Optional, List

from sqlalchemy import select, update, delete, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import hash_password, verify_password
from app.models.game import Game, GameAction, GamePlayer, GameResult
from app.models.ai_character import AICharacter
from app.models.room import Room, RoomPlayer
from app.models.user import User
from app.schemas.room import RoomDetailResponse, PlayerInfo
from app.services.ai_catalog import material_avatar_url
from app.db.session import async_session

ROOM_IDLE_CLEANUP_SECONDS = 60
ROOM_IDLE_SWEEP_INTERVAL_SECONDS = 15
_ROOM_IDLE_SWEEPER_TASK: asyncio.Task | None = None


def generate_room_code() -> str:
    """Generate a unique 8-character room code."""
    return secrets.token_hex(4).upper()


class RoomService:
    """Service for room operations."""

    room_player_model = RoomPlayer

    def __init__(self, db: AsyncSession):
        self.db = db

    @staticmethod
    def _active_players(room: Room) -> List[RoomPlayer]:
        return [player for player in room.players if player.status == "active"]

    @staticmethod
    def _active_human_players(room: Room) -> List[RoomPlayer]:
        return [player for player in room.players if player.status == "active" and player.user_id is not None]

    @staticmethod
    def _pending_players(room: Room) -> List[RoomPlayer]:
        return [player for player in room.players if player.status == "pending"]

    @staticmethod
    def _human_players_by_status(room: Room, statuses: set[str]) -> List[RoomPlayer]:
        return [
            player for player in room.players
            if player.user_id is not None and player.status in statuses
        ]

    @staticmethod
    def _latest_user_player(room: Room, user_id: int) -> Optional[RoomPlayer]:
        matches = [player for player in room.players if player.user_id == user_id]
        if not matches:
            return None
        return sorted(
            matches,
            key=lambda player: (
                player.joined_at or datetime.min,
                player.id or 0,
            ),
            reverse=True,
        )[0]

    @staticmethod
    def _next_available_seat(occupied_seats: set[int], max_players: int) -> Optional[int]:
        for seat_no in range(max_players):
            if seat_no not in occupied_seats:
                return seat_no
        return None

    async def _ensure_room_owner(self, room: Room) -> None:
        active_humans = sorted(self._active_human_players(room), key=lambda item: item.seat_no)
        if not active_humans:
            return

        designated_owner = next((item for item in active_humans if item.user_id == room.owner_user_id), None)
        if designated_owner is None:
            designated_owner = active_humans[0]
            room.owner_user_id = designated_owner.user_id

        for player in room.players:
            player.is_owner = player.id == designated_owner.id

    async def activate_pending_players(self, room: Room) -> bool:
        if room.status != "waiting" or room.current_game_id is not None:
            return False

        active_players = self._active_players(room)
        pending_players = sorted(
            self._pending_players(room),
            key=lambda player: (player.joined_at or datetime.min, player.id or 0),
        )
        if not pending_players:
            return False

        occupied_seats = {player.seat_no for player in active_players}
        changed = False
        for player in pending_players:
            if len(active_players) >= room.max_players:
                break
            if player.seat_no in occupied_seats:
                next_seat = self._next_available_seat(occupied_seats, room.max_players)
                if next_seat is None:
                    break
                player.seat_no = next_seat
            occupied_seats.add(player.seat_no)
            player.status = "active"
            player.left_at = None
            player.is_ready = player.ai_character_id is not None
            active_players.append(player)
            changed = True

        if changed:
            await self._ensure_room_owner(room)
        return changed

    async def create_room(
        self,
        owner_user_id: int,
        name: str,
        room_type: str = "casual",
        max_players: int = 6,
        small_blind: int = 10,
        big_blind: int = 20,
        initial_stack: int = 1000,
        turn_time_limit_sec: int = 20,
        allow_mid_join: bool = False,
        is_public: bool = True,
        password: Optional[str] = None
    ) -> Room:
        """Create a new room."""
        room_code = generate_room_code()
        password_hash = hash_password(password) if password else None

        room = Room(
            room_code=room_code,
            name=name,
            owner_user_id=owner_user_id,
            room_type=room_type,
            max_players=max_players,
            min_players_to_start=2,
            small_blind=small_blind,
            big_blind=big_blind,
            initial_stack=initial_stack,
            turn_time_limit_sec=turn_time_limit_sec,
            allow_mid_join=allow_mid_join,
            is_public=is_public,
            password_hash=password_hash,
            status="waiting"
        )
        self.db.add(room)
        await self.db.flush()

        # Add owner as first player
        player = RoomPlayer(
            room_id=room.id,
            user_id=owner_user_id,
            seat_no=0,
            display_name="Owner",  # Will be updated
            is_owner=True,
            is_ready=True,
            current_stack=initial_stack,
            join_source="create"
        )
        self.db.add(player)
        await self.db.commit()
        await self.db.refresh(room)

        return room

    @staticmethod
    def _utc_now() -> datetime:
        return datetime.now(timezone.utc)

    async def touch_room(self, room: Room | int) -> bool:
        room_obj = room if isinstance(room, Room) else await self.get_room_by_id(room)
        if room_obj is None:
            return False
        room_obj.version = int(room_obj.version or 0) + 1
        await self.db.flush()
        return True

    async def get_room_by_id(self, room_id: int) -> Optional[Room]:
        """Get a room by ID."""
        stmt = select(Room).where(Room.id == room_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_room_by_code(self, room_code: str) -> Optional[Room]:
        """Get a room by code."""
        stmt = select(Room).where(Room.room_code == room_code)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_room_with_players(self, room_id: int) -> Optional[Room]:
        """Get a room with its players loaded."""
        stmt = (
            select(Room)
            .options(selectinload(Room.players))
            .where(Room.id == room_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def _normalize_room_runtime_state(self, room: Room) -> bool:
        changed = False

        current_game = None
        if room.current_game_id is not None:
            current_game = await self.db.get(Game, room.current_game_id)
            if current_game is None or current_game.status == "finished":
                room.current_game_id = None
                changed = True

        if room.status == "playing" and room.current_game_id is None:
            room.status = "waiting"
            changed = True

        if room.status == "playing" and current_game is not None and current_game.status != "active":
            room.status = "waiting"
            room.current_game_id = None
            changed = True

        if room.status == "waiting" and room.current_game_id is not None and current_game is not None and current_game.status == "active":
            room.status = "playing"
            changed = True

        return changed

    async def list_public_rooms(self, limit: int = 50, offset: int = 0) -> List[Room]:
        """List public rooms available for joining."""
        stmt = (
            select(Room)
            .where(
                and_(
                    Room.status.in_(("waiting", "playing")),
                    Room.is_public == True,
                    Room.closed_at.is_(None)
                )
            )
            .order_by(Room.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        rooms = list(result.scalars().all())
        visible_rooms: list[Room] = []
        for room in rooms:
            detailed_room = await self.get_room_with_players(room.id)
            if detailed_room is None:
                continue
            normalized = await self._normalize_room_runtime_state(detailed_room)
            if normalized:
                await self.db.commit()
                await self.db.refresh(detailed_room)
            if not self._human_players_by_status(detailed_room, {"active", "pending"}):
                await self.destroy_room(detailed_room.id)
                continue
            if detailed_room.status == "playing" and detailed_room.current_game_id is None:
                continue
            if detailed_room.status not in {"waiting", "playing"}:
                continue
            visible_rooms.append(detailed_room)
        return visible_rooms

    async def join_room(
        self,
        room_id: int,
        user_id: int,
        display_name: str,
        password: Optional[str] = None,
        is_ai: bool = False,
        ai_character_id: Optional[int] = None,
        avatar_file_id: Optional[int] = None
    ) -> tuple[Optional[RoomPlayer], Optional[str]]:
        """
        Join a room as a player.
        Returns (player, error_message).
        """
        room = await self.get_room_with_players(room_id)
        if room is None:
            return None, "Room not found"

        active_players = self._active_players(room)
        pending_players = self._pending_players(room)
        active_humans = [player for player in active_players if player.user_id is not None]

        if active_players and not active_humans and not self._human_players_by_status(room, {"pending"}):
            await self.destroy_room(room_id)
            return None, "Room no longer available"

        if not is_ai:
            existing_player = next((player for player in active_players if player.user_id == user_id), None)
            if existing_player is not None:
                return existing_player, None
            existing_player = next((player for player in pending_players if player.user_id == user_id), None)
            if existing_player is not None:
                return existing_player, None

        # Check password if required
        if room.password_hash and not is_ai:
            if not password or not verify_password(password, room.password_hash):
                return None, "Invalid room password"

        if room.status not in {"waiting", "playing"}:
            return None, "Room is not accepting players"

        all_seated_players = [*active_players, *pending_players]
        previous_player = None if is_ai else self._latest_user_player(room, user_id)
        if previous_player is None and len(all_seated_players) >= room.max_players:
            return None, "Room is full"

        join_status = "active" if room.status == "waiting" else "pending"
        occupied_seats = {p.seat_no for p in all_seated_players if p.id != (previous_player.id if previous_player else None)}
        seat_no = previous_player.seat_no if previous_player and previous_player.seat_no not in occupied_seats else self._next_available_seat(occupied_seats, room.max_players)
        if seat_no is None:
            return None, "Room is full"

        if previous_player is not None and previous_player.status != "active":
            previous_player.seat_no = seat_no
            previous_player.display_name = display_name
            previous_player.display_avatar_file_id = avatar_file_id if not is_ai else None
            previous_player.left_at = None
            previous_player.status = join_status
            previous_player.is_ready = join_status == "active"
            previous_player.join_source = "manual" if not is_ai else "ai"
            if room.status == "waiting":
                await self._ensure_room_owner(room)
            await self.touch_room(room)
            await self.db.commit()
            await self.db.refresh(previous_player)
            return previous_player, None

        player = RoomPlayer(
            room_id=room_id,
            user_id=user_id if not is_ai else None,
            ai_character_id=ai_character_id if is_ai else None,
            seat_no=seat_no,
            display_name=display_name,
            display_avatar_file_id=avatar_file_id if not is_ai else None,
            is_owner=False,
            is_ready=join_status == "active",
            current_stack=room.initial_stack,
            join_source="manual" if not is_ai else "ai"
        )
        player.status = join_status
        self.db.add(player)
        if room.status == "waiting" and not is_ai and (not active_humans or not any(existing.is_owner and existing.user_id is not None for existing in active_players)):
            for existing in active_players:
                existing.is_owner = False
            player.is_owner = True
            player.is_ready = True
            room.owner_user_id = user_id
        await self.touch_room(room)
        await self.db.commit()
        await self.db.refresh(player)

        return player, None

    async def leave_room(self, room_id: int, user_id: int, *, dissolve: bool = False) -> bool:
        """Remove a player from a room, transferring ownership if needed."""
        room = await self.get_room_with_players(room_id)
        if room is None:
            return False

        player = next((item for item in room.players if item.user_id == user_id and item.status == "active"), None)
        if player is None:
            return False
        if dissolve and player.is_owner:
            return await self.destroy_room(room_id)
        if room.status == "playing" and room.current_game_id is not None:
            return False
        was_owner = player.is_owner

        remaining_players = [
            item for item in room.players
            if item.id != player.id and item.status == "active"
        ]
        remaining_humans = [item for item in remaining_players if item.user_id is not None]

        player.status = "left"
        player.left_at = datetime.utcnow()
        player.is_ready = False
        player.is_owner = False
        await self.db.flush()

        if not remaining_humans:
            await self.destroy_room(room_id)
            return True

        if was_owner:
            next_owner = sorted(remaining_humans, key=lambda item: item.seat_no)[0]
            next_owner.is_owner = True
            next_owner.is_ready = True
            room.owner_user_id = next_owner.user_id

        await self.touch_room(room)
        await self.db.commit()
        return True

    async def destroy_room(self, room_id: int) -> bool:
        """Close a room and clear active table state without deleting historical rows."""
        room = await self.get_room_with_players(room_id)
        if room is None:
            return False

        await self.cleanup_room_games(room_id, include_active=True)
        room.status = "closed"
        room.closed_at = datetime.utcnow()
        room.current_game_id = None
        for player in room.players:
            player.status = "left"
            player.left_at = player.left_at or datetime.utcnow()
            player.is_ready = False
            player.is_owner = False
        await self.db.commit()
        return True

    async def cleanup_room_games(self, room_id: int, include_active: bool = False) -> int:
        """Delete unfinished games and their related rows for a room."""
        game_stmt = select(Game.id).where(Game.room_id == room_id)
        if include_active:
            game_stmt = game_stmt.where(Game.status != "finished")
        else:
            game_stmt = game_stmt.where(
                and_(
                    Game.status != "finished",
                    Game.status != "active",
                )
            )

        game_ids = list((await self.db.execute(game_stmt)).scalars().all())
        if not game_ids:
            return 0

        await self.db.execute(delete(GameAction).where(GameAction.game_id.in_(game_ids)))
        await self.db.execute(delete(GameResult).where(GameResult.game_id.in_(game_ids)))
        await self.db.execute(delete(GamePlayer).where(GamePlayer.game_id.in_(game_ids)))
        await self.db.execute(delete(Game).where(Game.id.in_(game_ids)))
        await self.db.commit()
        return len(game_ids)

    async def destroy_current_game(self, room_id: int) -> bool:
        """Destroy the current table for a room and reset it to waiting."""
        room = await self.get_room_by_id(room_id)
        if room is None:
            return False

        destroyed_count = await self.cleanup_room_games(room_id, include_active=True)

        room.current_game_id = None
        if room.status == "playing":
            room.status = "waiting"

        players_stmt = select(RoomPlayer).where(
            and_(
                RoomPlayer.room_id == room_id,
                RoomPlayer.status == "active"
            )
        )
        players_result = await self.db.execute(players_stmt)
        for player in players_result.scalars().all():
            player.is_ready = player.ai_character_id is not None

        await self.db.commit()
        return destroyed_count > 0

    async def set_player_ready(self, room_id: int, user_id: int, ready: bool) -> bool:
        """Set player ready status."""
        stmt = (
            select(RoomPlayer)
            .where(
                and_(
                    RoomPlayer.room_id == room_id,
                    RoomPlayer.user_id == user_id
                )
            )
            .order_by((RoomPlayer.status == "active").desc(), RoomPlayer.joined_at.desc(), RoomPlayer.id.desc())
        )
        result = await self.db.execute(stmt)
        players = list(result.scalars().all())
        player = next((item for item in players if item.status == "active"), None)
        if player is None and ready and players:
            player = players[0]
        if player is None:
            return False
        room = await self.get_room_by_id(room_id)
        if room is None or room.status == "closed":
            return False
        if ready and player.status != "active":
            player.status = "active"
            player.left_at = None
        elif not ready and player.status != "active":
            return False
        if room is not None and ready and player.current_stack < room.big_blind:
            return False
        if room.owner_user_id == user_id:
            player.is_owner = True

        player.is_ready = ready
        await self.touch_room(room)
        await self.db.commit()
        await self.db.refresh(player)
        return True

    async def start_game(self, room_id: int) -> Optional[Room]:
        """Start a game in the room."""
        stmt = (
            update(Room)
            .where(Room.id == room_id)
            .values(status="playing", version=Room.version + 1)
        )
        await self.db.execute(stmt)
        await self.db.commit()
        return await self.get_room_by_id(room_id)

    async def close_room(self, room_id: int) -> bool:
        """Close a room."""
        stmt = (
            update(Room)
            .where(Room.id == room_id)
            .values(status="closed", closed_at=datetime.utcnow())
        )
        result = await self.db.execute(stmt)
        await self.db.commit()
        return result.rowcount > 0

    async def sweep_idle_finished_rooms(self, idle_seconds: int = ROOM_IDLE_CLEANUP_SECONDS) -> int:
        cutoff = self._utc_now() - timedelta(seconds=idle_seconds)
        stmt = (
            select(Room)
            .options(selectinload(Room.players))
            .where(
                and_(
                    Room.status == "waiting",
                    Room.current_game_id.is_(None),
                    Room.closed_at.is_(None),
                    Room.updated_at <= cutoff
                )
            )
        )
        result = await self.db.execute(stmt)
        rooms = list(result.scalars().all())
        cleaned = 0
        for room in rooms:
            finished_games_count = await self.db.execute(
                select(func.count()).where(
                    and_(
                        Game.room_id == room.id,
                        Game.status == "finished",
                    )
                )
            )
            if int(finished_games_count.scalar() or 0) <= 0:
                continue
            if await self.destroy_room(room.id):
                cleaned += 1
        return cleaned

    async def clear_all_rooms(self) -> int:
        stmt = select(Room.id).where(Room.closed_at.is_(None))
        room_ids = list((await self.db.execute(stmt)).scalars().all())
        cleared = 0
        for room_id in room_ids:
            if await self.destroy_room(int(room_id)):
                cleared += 1
        return cleared

    async def get_room_players(self, room_id: int) -> List[RoomPlayer]:
        """Get all players in a room."""
        stmt = select(RoomPlayer).where(
            and_(
                RoomPlayer.room_id == room_id,
                RoomPlayer.status == "active"
            )
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def build_room_detail_response(self, room_id: int) -> Optional[RoomDetailResponse]:
        """Build a serialized room snapshot for API responses and WebSocket pushes."""
        room = await self.get_room_with_players(room_id)
        if room is None:
            return None
        changed = await self._normalize_room_runtime_state(room)
        if room.status == "waiting" and await self.activate_pending_players(room):
            changed = True
        if changed:
            await self.db.commit()
            await self.db.refresh(room)

        active_players = [player for player in room.players if player.status == "active"]
        ai_ids = [player.ai_character_id for player in active_players if player.ai_character_id is not None]
        user_ids = [player.user_id for player in active_players if player.user_id is not None]
        ai_map: dict[int, AICharacter] = {}
        if ai_ids:
            ai_stmt = select(AICharacter).where(AICharacter.id.in_(ai_ids))
            ai_rows = (await self.db.execute(ai_stmt)).scalars().all()
            ai_map = {ai.id: ai for ai in ai_rows}
        user_avatar_map: dict[int, int | None] = {}
        if user_ids:
            user_stmt = select(User).where(User.id.in_(user_ids))
            user_rows = (await self.db.execute(user_stmt)).scalars().all()
            user_avatar_map = {user.id: user.display_avatar_file_id for user in user_rows}

        players = [
            PlayerInfo(
                seat_no=player.seat_no,
                user_id=player.user_id,
                display_name=player.display_name,
                avatar_url=(
                    material_avatar_url(ai_map[player.ai_character_id].name)
                    if player.ai_character_id in ai_map
                    else f"/api/files/{user_avatar_map[player.user_id]}"
                    if player.user_id in user_avatar_map and user_avatar_map[player.user_id]
                    else f"/api/files/{player.display_avatar_file_id}"
                    if player.display_avatar_file_id
                    else None
                ),
                is_owner=player.is_owner,
                is_ready=player.is_ready,
                current_stack=player.current_stack,
                is_ai=player.ai_character_id is not None,
                ai_id=player.ai_character_id,
                ai_title=ai_map[player.ai_character_id].title if player.ai_character_id in ai_map else None,
                ai_description=ai_map[player.ai_character_id].description if player.ai_character_id in ai_map else None,
                ai_personality_tags=ai_map[player.ai_character_id].personality_tags if player.ai_character_id in ai_map else [],
                ai_rating=ai_map[player.ai_character_id].rating if player.ai_character_id in ai_map else None,
                ai_chips=ai_map[player.ai_character_id].chips if player.ai_character_id in ai_map else None,
                status=player.status,
            )
            for player in active_players
        ]

        return RoomDetailResponse(
            id=room.id,
            room_code=room.room_code,
            name=room.name,
            room_type=room.room_type,
            max_players=room.max_players,
            small_blind=room.small_blind,
            big_blind=room.big_blind,
            initial_stack=room.initial_stack,
            status=room.status,
            player_count=len(players),
            created_at=room.created_at,
            owner_user_id=room.owner_user_id,
            current_game_id=room.current_game_id,
            players=players,
        )

    async def is_user_in_room(self, room_id: int, user_id: int) -> bool:
        """Check if a user is in a room."""
        stmt = select(RoomPlayer).where(
            and_(
                RoomPlayer.room_id == room_id,
                RoomPlayer.user_id == user_id,
                RoomPlayer.status.in_(("active", "pending"))
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is not None


async def run_room_idle_sweeper() -> None:
    while True:
        try:
            async with async_session() as db:
                service = RoomService(db)
                await service.sweep_idle_finished_rooms()
        except asyncio.CancelledError:
            raise
        except Exception:
            pass
        await asyncio.sleep(ROOM_IDLE_SWEEP_INTERVAL_SECONDS)


def start_room_idle_sweeper() -> None:
    global _ROOM_IDLE_SWEEPER_TASK
    if _ROOM_IDLE_SWEEPER_TASK is not None and not _ROOM_IDLE_SWEEPER_TASK.done():
        return
    _ROOM_IDLE_SWEEPER_TASK = asyncio.create_task(run_room_idle_sweeper())


async def stop_room_idle_sweeper() -> None:
    global _ROOM_IDLE_SWEEPER_TASK
    task = _ROOM_IDLE_SWEEPER_TASK
    _ROOM_IDLE_SWEEPER_TASK = None
    if task is None:
        return
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
