from datetime import datetime
from typing import Optional, Any
from sqlalchemy import BigInteger, String, Integer, DateTime, ForeignKey, Index, JSON, Boolean
from sqlalchemy.orm import relationship, mapped_column, Mapped
from sqlalchemy.sql import func
from app.db.base import Base


class Game(Base):
    __tablename__ = "games"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    room_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("rooms.id"), nullable=False)
    hand_no: Mapped[int] = mapped_column(Integer, nullable=False)
    dealer_seat_no: Mapped[int] = mapped_column(Integer, nullable=False)
    small_blind: Mapped[int] = mapped_column(Integer, nullable=False)
    big_blind: Mapped[int] = mapped_column(Integer, nullable=False)
    ante: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    phase: Mapped[str] = mapped_column(String(20), nullable=False, default="preflop")
    deck_seed: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    pot_amount: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    main_pot_amount: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    side_pots: Mapped[list] = mapped_column(JSON, nullable=False, default=[])
    board_cards: Mapped[list] = mapped_column(JSON, nullable=False, default=[])
    burn_cards: Mapped[list] = mapped_column(JSON, nullable=False, default=[])
    current_bet_amount: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    action_seat_no: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    action_deadline_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    state_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False, default={})
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="running")

    players = relationship("GamePlayer", back_populates="game", cascade="all, delete-orphan")
    actions = relationship("GameAction", back_populates="game", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_games_room_id", "room_id"),
    )


class GamePlayer(Base):
    __tablename__ = "game_players"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    game_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("games.id"), nullable=False)
    room_player_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("room_players.id"), nullable=True)
    display_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    user_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=True)
    ai_character_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("ai_characters.id"), nullable=True)
    seat_no: Mapped[int] = mapped_column(Integer, nullable=False)
    hole_cards: Mapped[list] = mapped_column(JSON, nullable=False, default=[])
    stack: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    current_bet: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    total_bet: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    is_connected: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True, default=True)
    stack_before: Mapped[int] = mapped_column(BigInteger, nullable=False)
    stack_after: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    current_round_bet: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    total_bet_amount: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    is_folded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_all_in: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_eliminated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    showdown_cards: Mapped[list] = mapped_column(JSON, nullable=False, default=[])
    hand_rank: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    hand_score: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    finish_place: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    result: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    profit_amount: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)

    game = relationship("Game", back_populates="players")

    __table_args__ = (
        Index("ix_game_players_game_seat", "game_id", "seat_no"),
    )


class GameAction(Base):
    __tablename__ = "game_actions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    game_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("games.id"), nullable=False)
    seat_no: Mapped[int] = mapped_column(Integer, nullable=False)
    actor_type: Mapped[str] = mapped_column(String(10), nullable=False)
    action_type: Mapped[str] = mapped_column(String(20), nullable=False)
    phase: Mapped[str] = mapped_column(String(20), nullable=False)
    amount: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    action_no: Mapped[int] = mapped_column(Integer, nullable=False)
    request_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    action_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    extra: Mapped[dict] = mapped_column(JSON, nullable=False, default={})

    game = relationship("Game", back_populates="actions")

    __table_args__ = (
        Index("ix_game_actions_game_no", "game_id", "action_no"),
    )


class GameResult(Base):
    __tablename__ = "game_results"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    game_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("games.id"), nullable=False)
    seat_no: Mapped[int] = mapped_column(Integer, nullable=False)
    final_stack: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    is_winner: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    hand_rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    hand_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    user_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=True)
    ai_character_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("ai_characters.id"), nullable=True)
    rank_place: Mapped[int] = mapped_column(Integer, nullable=False)
    win_chips: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    lose_chips: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    rating_change: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    settlement_detail: Mapped[dict] = mapped_column(JSON, nullable=False, default={})
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
