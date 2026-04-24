"""
WebSocket endpoint for real-time game communication.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from typing import Optional
from .manager import manager

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/user")
async def websocket_user_endpoint(
    websocket: WebSocket,
    token: Optional[str] = Query(None)
):
    """User-level WebSocket used for global notifications such as room invites."""
    if not token:
        await websocket.close(code=4001, reason="Missing token")
        return

    try:
        from app.core.security import decode_token
        payload = decode_token(token)
        user_id = int(payload.get("sub"))
    except Exception:
        await websocket.close(code=4001, reason="Invalid token")
        return

    conn_id = await manager.connect(
        websocket=websocket,
        user_id=user_id,
        room_id=None
    )

    try:
        await websocket.send_json({
            "type": "connected",
            "data": {"conn_id": conn_id, "user_id": user_id}
        })

        while True:
            data = await websocket.receive_json()
            if data.get("type") == "leave":
                manager.disconnect(conn_id)
                break
    except WebSocketDisconnect:
        manager.disconnect(conn_id)
    except Exception as e:
        await manager.send_error(conn_id, str(e))
        manager.disconnect(conn_id)


@router.websocket("/ws/rooms/{room_id}")
async def websocket_room_endpoint(
    websocket: WebSocket,
    room_id: int,
    token: Optional[str] = Query(None)
):
    """
    WebSocket endpoint for room and game communication.
    
    Connect: ws://host/ws/rooms/{room_id}?token={jwt_token}
    
    Messages sent by server:
    - {"type": "room_update", "data": {...}}
    - {"type": "game_state", "data": {...}}
    - {"type": "your_turn", "data": {...}}
    - {"type": "error", "data": {"message": "...", "code": "..."}}
    
    Messages received from client:
    - {"type": "join", "data": {"seat_no": int}}
    - {"type": "action", "data": {"action": "fold|call|check|bet|raise|all_in", "amount": int}}
    - {"type": "leave"}
    """
    user_id: Optional[int] = None
    
    # Validate token if provided
    if token:
        try:
            from app.core.security import decode_token
            payload = decode_token(token)
            user_id = payload.get("sub")
        except Exception:
            await websocket.close(code=4001, reason="Invalid token")
            return
    
    # Connect to room
    conn_id = await manager.connect(
        websocket=websocket,
        user_id=int(user_id) if user_id else None,
        room_id=room_id
    )
    
    try:
        await websocket.send_json({
            "type": "connected",
            "data": {"conn_id": conn_id, "room_id": room_id}
        })
        
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")
            
            if msg_type == "join":
                seat_no = data.get("data", {}).get("seat_no")
                if seat_no is not None:
                    info = manager.get_connection_info(conn_id)
                    if info:
                        info.seat_no = seat_no
                        
            elif msg_type == "action":
                # Forward game action to game service
                from app.services.game import GameService
                action_data = data.get("data", {})
                game_id = action_data.get("game_id")
                if game_id:
                    await handle_game_action(game_id, conn_id, action_data)
                    
            elif msg_type == "leave":
                manager.disconnect(conn_id)
                break
                
    except WebSocketDisconnect:
        manager.disconnect(conn_id)
    except Exception as e:
        await manager.send_error(conn_id, str(e))
        manager.disconnect(conn_id)


async def handle_game_action(game_id: int, conn_id: str, action_data: dict):
    """Handle game action received via WebSocket."""
    # This would integrate with the game service
    # For now, we acknowledge receipt
    await manager.send_personal_json(conn_id, {
        "type": "action_received",
        "data": {"status": "ok"}
    })
