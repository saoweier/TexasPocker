from datetime import datetime

from pydantic import BaseModel


class LeaderboardEntry(BaseModel):
    id: int
    name: str
    avatar_url: str | None = None
    kind: str
    title: str | None = None
    personality_tags: list[str] = []
    rating: int
    chips: int
    chips_delta: int
    total_games: int
    wins: int
    podiums: int
    win_rate: float
    top_finish_rate: float
    best_finish: int | None = None
    last_seen_at: datetime | None = None


class RecentGameParticipant(BaseModel):
    seat_no: int
    name: str
    is_ai: bool
    rank_place: int | None = None
    profit: int
    result: str | None = None
    hand_rank_name: str | None = None
    showdown_cards: list[str] = []


class RecentGameItem(BaseModel):
    game_id: int
    room_id: int
    hand_no: int
    phase: str
    board_cards: list[str] = []
    pot_amount: int
    started_at: datetime
    ended_at: datetime | None = None
    winner_names: list[str] = []
    participants: list[RecentGameParticipant]


class StatsSummary(BaseModel):
    finished_hands: int
    human_count: int
    ai_count: int
    active_competitors: int
    best_rating: int
    biggest_winner: LeaderboardEntry | None = None


class StatsOverviewResponse(BaseModel):
    summary: StatsSummary
    leaderboard: list[LeaderboardEntry]
    recent_games: list[RecentGameItem]
