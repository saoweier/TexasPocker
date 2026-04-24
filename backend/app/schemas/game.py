from pydantic import BaseModel
from datetime import datetime


class GameActionRequest(BaseModel):
    action: str
    amount: int | None = None


class GamePlayerState(BaseModel):
    seat_no: int
    display_name: str
    avatar_url: str | None = None
    is_ai: bool = False
    is_owner: bool = False
    is_ready: bool = False
    hole_cards: list[str] | None = None
    showdown_cards: list[str] | None = None
    stack: int
    current_bet: int
    is_folded: bool
    is_all_in: bool
    is_active: bool
    hand_rank_name: str | None = None
    result: str | None = None
    profit_amount: int = 0
    is_winner: bool = False


class GameStateResponse(BaseModel):
    id: int
    room_id: int
    phase: str
    status: str
    dealer_seat_no: int | None = None
    small_blind_seat_no: int | None = None
    big_blind_seat_no: int | None = None
    small_blind: int | None = None
    big_blind: int | None = None
    board_cards: list[str]
    pot_amount: int
    current_bet_amount: int
    action_seat_no: int | None
    players: list[GamePlayerState]
    my_seat_no: int | None = None
    my_cards: list[str] | None = None
    winner_seat_nos: list[int] = []
    winning_hand_name: str | None = None
    battle_ended: bool = False
    battle_end_reason: str | None = None

    class Config:
        from_attributes = True
