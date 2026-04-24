import logging

from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List
from app.db.session import get_db
from app.schemas.room import RoomCreate, RoomJoin, RoomResponse, RoomDetailResponse
from app.services.room import RoomService
from app.api.deps import get_current_user_id
from app.ws.manager import manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rooms", tags=["rooms"])


async def broadcast_room_snapshot(service: RoomService, room_id: int) -> None:
    room_snapshot = await service.build_room_detail_response(room_id)
    if room_snapshot is not None:
        await manager.send_room_update(room_id, room_snapshot.model_dump())


async def next_dealer_seat(db: AsyncSession, room_id: int, players: list) -> int:
    if not players:
        return 0

    from app.models.game import Game

    seats = sorted(player.seat_no for player in players)
    latest_game = (await db.execute(
        select(Game)
        .where(Game.room_id == room_id, Game.status == "finished")
        .order_by(Game.id.desc())
        .limit(1)
    )).scalar_one_or_none()

    if latest_game is None or latest_game.dealer_seat_no not in seats:
        return seats[0]

    dealer_index = seats.index(latest_game.dealer_seat_no)
    return seats[(dealer_index + 1) % len(seats)]


@router.get("", response_model=List[RoomResponse])
async def list_rooms(
    db: AsyncSession = Depends(get_db)
):
    """List public rooms available for joining."""
    service = RoomService(db)
    rooms = await service.list_public_rooms()
    
    room_ids = [room.id for room in rooms]
    player_count_map: dict[int, int] = {}
    if room_ids:
        count_stmt = (
            select(func.count(), RoomService.room_player_model.room_id)
            .where(
                RoomService.room_player_model.room_id.in_(room_ids),
                RoomService.room_player_model.status == "active",
            )
            .group_by(RoomService.room_player_model.room_id)
        )
        counts = await db.execute(count_stmt)
        player_count_map = {room_id: count for count, room_id in counts.all()}

    return [
        RoomResponse(
            id=r.id,
            room_code=r.room_code,
            name=r.name,
            room_type=r.room_type,
            max_players=r.max_players,
            small_blind=r.small_blind,
            big_blind=r.big_blind,
            initial_stack=r.initial_stack,
            status=r.status,
            player_count=player_count_map.get(r.id, 0),
            created_at=r.created_at,
            owner_user_id=r.owner_user_id,
            current_game_id=r.current_game_id
        )
        for r in rooms
    ]


@router.post("", response_model=RoomResponse)
async def create_room(
    payload: RoomCreate,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Create a new room."""
    service = RoomService(db)
    
    # Get user's display name from auth service
    from app.services.auth import AuthService
    auth_service = AuthService(db)
    user = await auth_service.get_user_by_id(user_id)
    display_name = user.username if user else "Player"
    
    room = await service.create_room(
        owner_user_id=user_id,
        name=payload.name,
        room_type=payload.room_type,
        max_players=payload.max_players,
        small_blind=payload.small_blind,
        big_blind=payload.big_blind,
        initial_stack=payload.initial_stack,
        turn_time_limit_sec=payload.turn_time_limit_sec,
        allow_mid_join=payload.allow_mid_join,
        is_public=payload.is_public,
        password=payload.password
    )
    
    # Update owner's display name
    from app.models.room import RoomPlayer
    stmt = select(RoomPlayer).where(
        RoomPlayer.room_id == room.id,
        RoomPlayer.is_owner == True
    )
    result = await db.execute(stmt)
    owner_player = result.scalar_one_or_none()
    if owner_player:
        owner_player.display_name = display_name
        owner_player.display_avatar_file_id = user.display_avatar_file_id if user else None
        await db.commit()
    
    return RoomResponse(
        id=room.id,
        room_code=room.room_code,
        name=room.name,
        room_type=room.room_type,
        max_players=room.max_players,
        small_blind=room.small_blind,
        big_blind=room.big_blind,
        initial_stack=room.initial_stack,
        status=room.status,
        player_count=1,
        created_at=room.created_at,
        owner_user_id=room.owner_user_id,
        current_game_id=room.current_game_id
    )


@router.get("/{room_id}", response_model=RoomDetailResponse)
async def get_room(
    room_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get room details with players."""
    service = RoomService(db)
    room_detail = await service.build_room_detail_response(room_id)

    if not room_detail:
        raise HTTPException(status_code=404, detail="Room not found")

    return room_detail


@router.post("/join")
async def join_room(
    payload: RoomJoin,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Join a room by code."""
    service = RoomService(db)
    
    # Find room by code
    room = await service.get_room_by_code(payload.room_code)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    
    # Get user's display name
    from app.services.auth import AuthService
    auth_service = AuthService(db)
    user = await auth_service.get_user_by_id(user_id)
    display_name = user.username if user else "Player"
    
    player, error = await service.join_room(
        room_id=room.id,
        user_id=user_id,
        display_name=display_name,
        password=payload.password,
        avatar_file_id=user.display_avatar_file_id if user else None
    )
    
    if error:
        raise HTTPException(status_code=400, detail=error)

    await broadcast_room_snapshot(service, room.id)
    
    return {"room_id": room.id, "seat_no": player.seat_no, "join_status": player.status}


@router.post("/{room_id}/join")
async def join_room_by_id(
    room_id: int,
    payload: dict = Body(default={}),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Join a room by room id."""
    service = RoomService(db)

    room = await service.get_room_by_id(room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    from app.services.auth import AuthService
    auth_service = AuthService(db)
    user = await auth_service.get_user_by_id(user_id)
    display_name = user.username if user else "Player"

    player, error = await service.join_room(
        room_id=room_id,
        user_id=user_id,
        display_name=display_name,
        password=payload.get("password"),
        avatar_file_id=user.display_avatar_file_id if user else None
    )

    if error:
        raise HTTPException(status_code=400, detail=error)

    await broadcast_room_snapshot(service, room_id)

    return {"room_id": room.id, "seat_no": player.seat_no, "join_status": player.status}


@router.post("/{room_id}/ready")
async def toggle_ready(
    room_id: int,
    payload: dict = Body(default={}),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Toggle player ready status. The owner starts games manually."""
    service = RoomService(db)

    # --- 1. Verify membership ---------------------------------------------------
    room_with_players = await service.get_room_with_players(room_id)
    if room_with_players is None:
        raise HTTPException(status_code=404, detail="Room not found")
    if room_with_players.status == "closed":
        raise HTTPException(status_code=400, detail="Room is closed")

    player = next(
        (p for p in room_with_players.players if p.user_id == user_id and p.status == "active"),
        None,
    )
    if player is None:
        player = next((p for p in room_with_players.players if p.user_id == user_id), None)
    if player is None:
        raise HTTPException(status_code=400, detail="Not in this room")

    # --- 2. Resolve desired ready state -----------------------------------------
    current_ready = player.is_ready if player.status == "active" else False

    target_ready = payload.get("ready")
    if isinstance(target_ready, bool):
        next_ready = target_ready
    else:
        next_ready = not current_ready

    # --- 3. Persist the ready flag -----------------------------------------------
    success = await service.set_player_ready(room_id, user_id, next_ready)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to update ready state, possibly due to insufficient chips")

    # Force SQLAlchemy to discard cached objects so subsequent queries use the
    # committed ready state.
    db.expire_all()

    auto_started_game_id = None
    if next_ready and payload.get("auto_start_when_ready") is True:
        from app.services.game import GameService

        fresh_room = await service.get_room_by_id(room_id)
        fresh_players = await service.get_room_players(room_id)
        if (
            fresh_room is not None
            and fresh_room.status == "waiting"
            and fresh_room.current_game_id is None
            and len(fresh_players) >= 2
            and all(player.ai_character_id is not None or player.is_ready for player in fresh_players)
        ):
            game_service = GameService(db)
            for room_player in fresh_players:
                if room_player.current_stack < fresh_room.big_blind:
                    room_player.current_stack = fresh_room.initial_stack
            await db.flush()
            dealer_seat_no = await next_dealer_seat(db, room_id, fresh_players)
            try:
                game = await game_service.create_game(room_id, dealer_seat_no)
            except ValueError:
                game = None
            if game is not None:
                fresh_room.status = "playing"
                fresh_room.current_game_id = game.id
                await db.commit()
                auto_started_game_id = game.id

    await broadcast_room_snapshot(service, room_id)

    return {
        "status": "ready" if next_ready else "not_ready",
        "auto_started": auto_started_game_id is not None,
        "game_id": auto_started_game_id,
    }


@router.post("/{room_id}/leave")
async def leave_room(
    room_id: int,
    payload: dict = Body(default={}),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Leave a room."""
    service = RoomService(db)
    room = await service.get_room_with_players(room_id)
    leaving_player = None
    affected_user_ids: list[int] = []
    if room is not None:
        leaving_player = next((p for p in room.players if p.user_id == user_id and p.status == "active"), None)
        affected_user_ids = [
            p.user_id for p in room.players
            if p.status == "active" and p.user_id is not None
        ]
    dissolve = bool(payload.get("dissolve"))
    was_owner = bool(leaving_player is not None and leaving_player.is_owner)
    success = await service.leave_room(room_id, user_id, dissolve=dissolve)
    
    if not success:
        detail = "Current hand is in progress. You can leave after this hand settles." if room and room.status == "playing" else "Cannot leave room"
        raise HTTPException(status_code=400, detail=detail)

    if dissolve and was_owner:
        closed_payload = {
            "room_id": room_id,
            "room_name": room.name if room else "Room",
            "reason": "房主已解散房间。",
            "board_cards": [],
            "winning_hand_name": None,
            "winner_seat_nos": [],
            "players": [],
        }
        await manager.broadcast_to_room(room_id, {"type": "room_closed", "data": closed_payload})
        await manager.send_room_closed(affected_user_ids, closed_payload)
    else:
        await broadcast_room_snapshot(service, room_id)
    
    return {"status": "left"}


@router.post("/{room_id}/touch")
async def touch_room(
    room_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Mark a room as recently interacted with by a current participant."""
    service = RoomService(db)
    in_room = await service.is_user_in_room(room_id, user_id)
    if not in_room:
        raise HTTPException(status_code=400, detail="Not in this room")

    room = await service.get_room_by_id(room_id)
    if room is None or room.status == "closed":
        raise HTTPException(status_code=404, detail="Room not found")

    await service.touch_room(room)
    await db.commit()
    return {"status": "touched", "room_id": room_id}


@router.post("/{room_id}/force-close")
async def force_close_waiting_room(
    room_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Force close a waiting room owned by the current user."""
    service = RoomService(db)
    room = await service.get_room_by_id(room_id)

    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    if room.owner_user_id != user_id:
        raise HTTPException(status_code=403, detail="Only room owner can close this room")
    if room.status != "waiting":
        raise HTTPException(status_code=400, detail="Only waiting rooms can be closed from the lobby")

    closed = await service.destroy_room(room_id)
    if not closed:
        raise HTTPException(status_code=400, detail="Failed to close room")

    await manager.send_room_update(room_id, {
        "id": room_id,
        "status": "closed",
        "players": [],
        "player_count": 0,
    })

    return {"status": "closed", "room_id": room_id}


@router.post("/{room_id}/dissolve-settle")
async def dissolve_and_settle_room(
    room_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Force-settle the current table, push settlement, and dissolve the room."""
    from app.services.game import GameService, schedule_game_timeout_watch

    service = RoomService(db)
    room = await service.get_room_with_players(room_id)

    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    if room.owner_user_id != user_id:
        raise HTTPException(status_code=403, detail="Only room owner can dissolve this room")
    if room.status == "closed":
        raise HTTPException(status_code=400, detail="Room is already closed")

    affected_user_ids = [
        player.user_id for player in room.players
        if player.user_id is not None
    ]
    game_service = GameService(db)
    try:
        payload = await game_service.force_settle_and_close_room(
            room_id,
            "房主已解散牌桌，当前牌局已结算。",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    await manager.broadcast_to_room(room_id, {"type": "room_closed", "data": payload})
    await manager.send_room_closed(affected_user_ids, payload)

    return {"status": "closed", "room_id": room_id}


@router.post("/{room_id}/end-battle")
async def end_battle(
    room_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Force-settle the current battle and keep the room available for the next battle."""
    from app.services.game import GameService, schedule_game_timeout_watch

    service = RoomService(db)
    room = await service.get_room_by_id(room_id)

    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    if room.owner_user_id != user_id:
        raise HTTPException(status_code=403, detail="Only room owner can end this battle")
    if room.status != "playing" or not room.current_game_id:
        raise HTTPException(status_code=400, detail="No active battle to end")

    game_service = GameService(db)
    try:
        game = await game_service.force_settle_room(room_id, "房主结束了本次对战。")
        game_state = await game_service.build_game_state_response(game.id, None, resolve_ai=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    await manager.send_game_state_update(
        room_id,
        game_state.model_dump(),
        action_seat_no=None,
    )
    await broadcast_room_snapshot(service, room_id)

    return game_state


@router.post("/{room_id}/add-ai")
async def add_ai(
    room_id: int,
    payload: dict = Body(...),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Add an AI player to the room."""
    ai_character_id = payload.get("ai_character_id")
    service = RoomService(db)
    
    # Check if user is room owner
    room = await service.get_room_by_id(room_id)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    if room.owner_user_id != user_id:
        raise HTTPException(status_code=403, detail="Only room owner can add AI")
    
    # Get AI character info
    from sqlalchemy import select
    from app.models.ai_character import AICharacter
    stmt = select(AICharacter).where(AICharacter.id == ai_character_id)
    result = await db.execute(stmt)
    ai_char = result.scalar_one_or_none()
    
    if not ai_char:
        raise HTTPException(status_code=404, detail="AI character not found")
    
    player, error = await service.join_room(
        room_id=room_id,
        user_id=0,  # AI has no user_id
        display_name=ai_char.name,
        is_ai=True,
        ai_character_id=ai_character_id
    )
    
    if error:
        raise HTTPException(status_code=400, detail=error)

    await broadcast_room_snapshot(service, room_id)
    
    return {"status": "ai_added", "seat_no": player.seat_no}


@router.post("/{room_id}/invite")
async def invite_user_to_room(
    room_id: int,
    payload: dict = Body(...),
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Send a realtime room invite to an online user."""
    target_user_id = payload.get("user_id")
    if not isinstance(target_user_id, int):
        raise HTTPException(status_code=400, detail="user_id is required")
    if target_user_id == user_id:
        raise HTTPException(status_code=400, detail="Cannot invite yourself")

    service = RoomService(db)
    room = await service.get_room_with_players(room_id)
    if room is None:
        raise HTTPException(status_code=404, detail="Room not found")

    inviter = next((player for player in room.players if player.user_id == user_id and player.status == "active"), None)
    if inviter is None:
        raise HTTPException(status_code=400, detail="You are not in this room")
    if room.status != "waiting":
        raise HTTPException(status_code=400, detail="Room is not accepting invites")
    if any(player.user_id == target_user_id and player.status == "active" for player in room.players):
        raise HTTPException(status_code=400, detail="User is already in this room")

    from app.models.user import User

    target = await db.get(User, target_user_id)
    if target is None or not target.is_active:
        raise HTTPException(status_code=404, detail="User not found")

    sent = await manager.send_to_user(target_user_id, {
        "type": "room_invite",
        "data": {
            "room_id": room.id,
            "room_code": room.room_code,
            "room_name": room.name,
            "inviter_user_id": user_id,
            "inviter_name": inviter.display_name,
        }
    })
    if sent <= 0:
        raise HTTPException(status_code=400, detail="User is not online")

    return {"status": "sent", "sent": sent}


@router.post("/{room_id}/start")
async def start_game(
    room_id: int,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Start a game in the room."""
    from app.services.game import GameService, schedule_game_timeout_watch
    from sqlalchemy import select
    from app.models.game import Game
    from app.models.room import Room, RoomPlayer
    service = RoomService(db)
    
    # Get room
    room_stmt = select(Room).where(Room.id == room_id)
    result = await db.execute(room_stmt)
    room = result.scalar_one_or_none()
    
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    
    # Self-heal stale room state after a finished hand.
    if room.current_game_id:
        existing_game = await db.get(Game, room.current_game_id)
        if existing_game is None or existing_game.status == "finished":
            room.current_game_id = None
            if room.status != "waiting":
                room.status = "waiting"
            await db.flush()

    # Check if user is room owner
    if room.owner_user_id != user_id:
        raise HTTPException(status_code=403, detail="Only room owner can start the game")
    
    # Check minimum players
    players_stmt = select(RoomPlayer).where(
        and_(
            RoomPlayer.room_id == room_id,
            RoomPlayer.status == "active"
        )
    )
    players_result = await db.execute(players_stmt)
    players = list(players_result.scalars().all())
    
    if len(players) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 players to start")

    not_ready_humans = [
        player for player in players
        if player.ai_character_id is None and not player.is_ready
    ]
    if not_ready_humans:
        raise HTTPException(status_code=400, detail="All human players must be ready before starting")

    if room.status != "waiting":
        raise HTTPException(status_code=400, detail=f"Room is not in waiting state: {room.status}")

    if room.current_game_id:
        raise HTTPException(status_code=400, detail=f"Room already has an active game: {room.current_game_id}")

    await service.cleanup_room_games(room_id)
    
    game_service = GameService(db)
    dealer_seat_no = await next_dealer_seat(db, room_id, players)
    try:
        game = await game_service.create_game(room_id, dealer_seat_no)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    
    # Update room status to playing
    room.status = "playing"
    room.current_game_id = game.id
    await db.commit()
    await broadcast_room_snapshot(service, room_id)
    schedule_game_timeout_watch(game.id)

    return {"game_id": game.id}
