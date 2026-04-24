from datetime import datetime
from typing import Optional
from sqlalchemy import BigInteger, String, Integer, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship, mapped_column, Mapped
from sqlalchemy.sql import func
from app.db.base import Base


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    room_code: Mapped[str] = mapped_column(String(12), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    owner_user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=False)
    room_type: Mapped[str] = mapped_column(String(20), nullable=False)
    max_players: Mapped[int] = mapped_column(Integer, nullable=False)
    min_players_to_start: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    small_blind: Mapped[int] = mapped_column(Integer, nullable=False)
    big_blind: Mapped[int] = mapped_column(Integer, nullable=False)
    initial_stack: Mapped[int] = mapped_column(Integer, nullable=False)
    turn_time_limit_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    allow_mid_join: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    password_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="waiting")
    current_game_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    owner = relationship("User", back_populates="room_ownerships")
    players = relationship("RoomPlayer", back_populates="room", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_rooms_owner_status", "owner_user_id", "status"),
    )


class RoomPlayer(Base):
    __tablename__ = "room_players"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    room_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("rooms.id"), nullable=False)
    user_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=True)
    ai_character_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("ai_characters.id"), nullable=True)
    seat_no: Mapped[int] = mapped_column(Integer, nullable=False)
    display_name: Mapped[str] = mapped_column(String(50), nullable=False)
    display_avatar_file_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    is_owner: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_ready: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    current_stack: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    join_source: Mapped[str] = mapped_column(String(20), nullable=False, default="manual")
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    left_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")

    room = relationship("Room", back_populates="players")
    user = relationship("User")
    ai_character = relationship("AICharacter")

    __table_args__ = (
        Index("ix_room_players_room_seat", "room_id", "seat_no"),
    )
