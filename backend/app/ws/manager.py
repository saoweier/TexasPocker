"""
WebSocket connection manager for real-time game communication.
"""
import json
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime

from fastapi import WebSocket


@dataclass
class ConnectionInfo:
    """Information about a WebSocket connection."""
    websocket: WebSocket
    user_id: Optional[int] = None
    room_id: Optional[int] = None
    seat_no: Optional[int] = None
    is_ai: bool = False
    connected_at: datetime = field(default_factory=datetime.utcnow)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time game state updates.
    
    Supports:
    - User connections (authenticated via user_id)
    - Room-based subscriptions
    - Broadcasting to room players
    - Private messages
    """

    def __init__(self):
        # All active connections by their websocket ID
        self._connections: Dict[str, ConnectionInfo] = {}
        
        # User ID to connection mapping (for auth'd users)
        self._user_connections: Dict[int, Set[str]] = {}
        
        # Room ID to set of connection IDs
        self._room_connections: Dict[int, Set[str]] = {}

    async def connect(
        self,
        websocket: WebSocket,
        user_id: Optional[int] = None,
        room_id: Optional[int] = None,
        seat_no: Optional[int] = None,
        is_ai: bool = False
    ) -> str:
        """
        Accept a WebSocket connection and register it.
        Returns the connection ID.
        """
        await websocket.accept()
        
        conn_id = f"{id(websocket)}"
        info = ConnectionInfo(
            websocket=websocket,
            user_id=user_id,
            room_id=room_id,
            seat_no=seat_no,
            is_ai=is_ai
        )
        
        self._connections[conn_id] = info
        
        if user_id is not None:
            if user_id not in self._user_connections:
                self._user_connections[user_id] = set()
            self._user_connections[user_id].add(conn_id)
        
        if room_id is not None:
            if room_id not in self._room_connections:
                self._room_connections[room_id] = set()
            self._room_connections[room_id].add(conn_id)
        
        return conn_id

    def disconnect(self, conn_id: str) -> None:
        """Remove a connection."""
        if conn_id not in self._connections:
            return
        
        info = self._connections[conn_id]
        
        # Remove from user connections
        if info.user_id is not None and info.user_id in self._user_connections:
            self._user_connections[info.user_id].discard(conn_id)
            if not self._user_connections[info.user_id]:
                del self._user_connections[info.user_id]
        
        # Remove from room connections
        if info.room_id is not None and info.room_id in self._room_connections:
            self._room_connections[info.room_id].discard(conn_id)
            if not self._room_connections[info.room_id]:
                del self._room_connections[info.room_id]
        
        del self._connections[conn_id]

    async def send_personal_json(self, conn_id: str, data: dict) -> bool:
        """Send JSON to a specific connection. Returns True if sent."""
        if conn_id not in self._connections:
            return False
        
        try:
            await self._connections[conn_id].websocket.send_json(data)
            return True
        except Exception:
            self.disconnect(conn_id)
            return False

    async def send_to_user(self, user_id: int, data: dict) -> int:
        """
        Send JSON to all connections for a user.
        Returns number of connections successfully sent to.
        """
        if user_id not in self._user_connections:
            return 0
        
        sent = 0
        for conn_id in list(self._user_connections[user_id]):
            if await self.send_personal_json(conn_id, data):
                sent += 1
        
        return sent

    async def broadcast_to_room(
        self, 
        room_id: int, 
        data: dict, 
        exclude_conn_ids: Optional[List[str]] = None
    ) -> int:
        """
        Broadcast JSON to all connections in a room.
        Returns number of connections successfully sent to.
        """
        if room_id not in self._room_connections:
            return 0
        
        exclude_set = set(exclude_conn_ids or [])
        sent = 0
        
        for conn_id in list(self._room_connections[room_id]):
            if conn_id in exclude_set:
                continue
            if await self.send_personal_json(conn_id, data):
                sent += 1
        
        return sent

    async def broadcast_to_room_except_seat(
        self,
        room_id: int,
        data: dict,
        except_seat_no: int
    ) -> int:
        """Broadcast to room but exclude a specific seat."""
        exclude = [
            conn_id for conn_id, info in self._connections.items()
            if info.room_id == room_id and info.seat_no == except_seat_no
        ]
        return await self.broadcast_to_room(room_id, data, exclude)

    async def send_to_seat(
        self,
        room_id: int,
        seat_no: int,
        data: dict
    ) -> bool:
        """Send JSON to a specific seat in a room."""
        for conn_id, info in self._connections.items():
            if info.room_id == room_id and info.seat_no == seat_no:
                return await self.send_personal_json(conn_id, data)
        return False

    def get_room_connection_count(self, room_id: int) -> int:
        """Get number of connections in a room."""
        return len(self._room_connections.get(room_id, set()))

    def get_user_connection_count(self, user_id: int) -> int:
        """Get number of connections for a user."""
        return len(self._user_connections.get(user_id, set()))

    def is_user_connected(self, user_id: int) -> bool:
        """Check if user has any active connections."""
        return user_id in self._user_connections and len(self._user_connections[user_id]) > 0

    def get_connected_user_ids(self) -> Set[int]:
        """Return IDs of users with at least one active WebSocket connection."""
        return set(self._user_connections.keys())

    def get_connection_info(self, conn_id: str) -> Optional[ConnectionInfo]:
        """Get connection info by ID."""
        return self._connections.get(conn_id)

    def get_room_player_connections(self, room_id: int) -> List[ConnectionInfo]:
        """Get all player connections in a room."""
        return [
            info for info in self._connections.values()
            if info.room_id == room_id and not info.is_ai
        ]

    async def send_game_state_update(
        self,
        room_id: int,
        game_state: dict,
        action_seat_no: Optional[int] = None
    ) -> int:
        """
        Send game state update to all players in a room.
        Optionally targets a specific player's turn.
        """
        sent = 0
        if action_seat_no is not None:
            # Send to everyone including the actor first
            sent = await self.broadcast_to_room(room_id, {
                "type": "game_state",
                "data": game_state
            })
            # Then send "your turn" to the actor
            await self.send_to_seat(room_id, action_seat_no, {
                "type": "your_turn",
                "data": game_state
            })
        else:
            sent = await self.broadcast_to_room(room_id, {
                "type": "game_state",
                "data": game_state
            })
        return sent

    async def send_room_update(self, room_id: int, room_state: dict) -> int:
        """Send room state update to all players in a room."""
        return await self.broadcast_to_room(room_id, {
            "type": "room_update",
            "data": room_state
        })

    async def send_room_closed(self, user_ids: List[int], payload: dict) -> int:
        """Send terminal room settlement to affected human users."""
        sent = 0
        for user_id in set(user_ids):
            sent += await self.send_to_user(user_id, {
                "type": "room_closed",
                "data": payload
            })
        return sent

    async def send_error(self, conn_id: str, message: str, code: str = "error") -> bool:
        """Send an error message to a connection."""
        return await self.send_personal_json(conn_id, {
            "type": "error",
            "data": {"message": message, "code": code}
        })


# Global connection manager instance
manager = ConnectionManager()
