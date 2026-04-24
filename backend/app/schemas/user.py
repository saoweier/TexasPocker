from pydantic import BaseModel
from datetime import datetime


class UserProfile(BaseModel):
    id: int
    email: str
    username: str
    avatar_url: str | None = None
    bio: str | None = None
    rating: int
    chips: int
    total_games: int
    wins: int
    win_rate: float
    created_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    username: str | None = None
    bio: str | None = None


class UserTechniqueMetric(BaseModel):
    key: str
    label: str
    value: int
    note: str


class UserTechniqueProfile(BaseModel):
    hands_played: int
    actions_taken: int
    vpip_rate: float
    raise_rate: float
    fold_rate: float
    showdown_rate: float
    net_profit: int
    best_finish: int | None = None
    style_title: str
    style_summary: str
    metrics: list[UserTechniqueMetric]
