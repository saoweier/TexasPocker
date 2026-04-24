from pydantic import BaseModel
from datetime import datetime


class AICharacterResponse(BaseModel):
    id: int
    code: str
    name: str
    title: str | None = None
    rarity: str
    description: str | None = None
    personality_tags: list[str]
    strategy_profile: dict = {}
    rating: int
    chips: int
    total_games: int
    wins: int
    difficulty: int
    avatar_url: str | None = None
    portrait_url: str | None = None

    class Config:
        from_attributes = True


class AIDialogueResponse(BaseModel):
    id: int
    scene: str
    mood: str | None
    content: str

    class Config:
        from_attributes = True
