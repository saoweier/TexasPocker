from pydantic import BaseModel, Field
from datetime import datetime


class RoomCreate(BaseModel):
    name: str = Field(..., max_length=100)
    room_type: str = Field(default="casual")
    max_players: int = Field(default=6, ge=2, le=8)
    small_blind: int = Field(default=10, ge=1)
    big_blind: int = Field(default=20, ge=1)
    initial_stack: int = Field(default=1000, ge=100)
    turn_time_limit_sec: int = Field(default=20, ge=5, le=60)
    allow_mid_join: bool = False
    is_public: bool = True
    password: str | None = None


class RoomJoin(BaseModel):
    room_code: str
    password: str | None = None


class PlayerInfo(BaseModel):
    seat_no: int
    user_id: int | None = None
    display_name: str
    avatar_url: str | None = None
    is_owner: bool
    is_ready: bool
    current_stack: int = 0
    is_ai: bool
    ai_id: int | None = None
    ai_title: str | None = None
    ai_description: str | None = None
    ai_personality_tags: list[str] = []
    ai_rating: int | None = None
    ai_chips: int | None = None
    status: str


class RoomResponse(BaseModel):
    id: int
    room_code: str
    name: str
    room_type: str
    max_players: int
    small_blind: int
    big_blind: int
    initial_stack: int
    status: str
    player_count: int
    created_at: datetime
    owner_user_id: int | None = None
    current_game_id: int | None = None

    class Config:
        from_attributes = True


class RoomDetailResponse(RoomResponse):
    players: list[PlayerInfo]
