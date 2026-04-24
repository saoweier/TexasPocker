from datetime import datetime
from typing import Optional
from sqlalchemy import BigInteger, String, Integer, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship, mapped_column, Mapped
from sqlalchemy.sql import func
from app.db.base import Base


class AICharacter(Base):
    __tablename__ = "ai_characters"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    avatar_file_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("files.id"), nullable=True)
    portrait_file_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("files.id"), nullable=True)
    title: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    rarity: Mapped[str] = mapped_column(String(20), nullable=False, default="normal")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    world_view: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    personality_tags: Mapped[list] = mapped_column(JSON, nullable=False, default=[])
    speech_style: Mapped[dict] = mapped_column(JSON, nullable=False, default={})
    strategy_profile: Mapped[dict] = mapped_column(JSON, nullable=False, default={})
    rating: Mapped[int] = mapped_column(Integer, nullable=False, default=1200)
    chips: Mapped[int] = mapped_column(BigInteger, nullable=False, default=10000)
    total_games: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    wins: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    difficulty: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    dialogues = relationship("AIDialogue", back_populates="character")


class AIDialogue(Base):
    __tablename__ = "ai_dialogues"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    ai_character_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("ai_characters.id"), nullable=False)
    scene: Mapped[str] = mapped_column(String(50), nullable=False)
    mood: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    content: Mapped[str] = mapped_column(String(255), nullable=False)
    weight: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    character = relationship("AICharacter", back_populates="dialogues")
