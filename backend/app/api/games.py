from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_id, get_optional_user_id
from app.db.session import get_db
from app.schemas.game import GameActionRequest, GameStateResponse
from app.services.game import GameService, schedule_game_timeout_watch
from app.services.room import RoomService
from app.ws.manager import manager

router = APIRouter(prefix="/games", tags=["games"])


@router.get("/{game_id}", response_model=GameStateResponse)
async def get_game(
    game_id: int,
    user_id: int | None = Depends(get_optional_user_id),
    db: AsyncSession = Depends(get_db)
):
    service = GameService(db)
    try:
        return await service.build_game_state_response(game_id, user_id, resolve_ai=False)
    except ValueError:
        raise HTTPException(status_code=404, detail="Game not found")


@router.post("/{game_id}/ai-step", response_model=GameStateResponse)
async def step_ai(
    game_id: int,
    user_id: int | None = Depends(get_optional_user_id),
    db: AsyncSession = Depends(get_db)
):
    service = GameService(db)
    try:
        game = await service.ensure_ai_progress(game_id)
        viewer_state = await service.build_game_state_response(game_id, user_id, resolve_ai=False)
        broadcast_state = await service.build_game_state_response(game_id, None, resolve_ai=False)
    except ValueError:
        raise HTTPException(status_code=404, detail="Game not found")

    await manager.send_game_state_update(
        game.room_id,
        broadcast_state.model_dump(),
        action_seat_no=broadcast_state.action_seat_no
    )
    schedule_game_timeout_watch(game.id)
    if broadcast_state.status == "finished":
        room_snapshot = await RoomService(db).build_room_detail_response(game.room_id)
        if room_snapshot is not None:
            await manager.send_room_update(game.room_id, room_snapshot.model_dump())
    return viewer_state


@router.post("/{game_id}/action")
async def submit_action(
    game_id: int,
    payload: GameActionRequest,
    user_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    service = GameService(db)
    try:
        game = await service.process_action(game_id, user_id, payload.action, payload.amount)
        viewer_state = await service.build_game_state_response(game_id, user_id, resolve_ai=False)
        broadcast_state = await service.build_game_state_response(game_id, None, resolve_ai=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    await manager.send_game_state_update(
        game.room_id,
        broadcast_state.model_dump(),
        action_seat_no=broadcast_state.action_seat_no
    )
    schedule_game_timeout_watch(game.id)
    if broadcast_state.status == "finished":
        room_snapshot = await RoomService(db).build_room_detail_response(game.room_id)
        if room_snapshot is not None:
            await manager.send_room_update(game.room_id, room_snapshot.model_dump())

    return viewer_state
