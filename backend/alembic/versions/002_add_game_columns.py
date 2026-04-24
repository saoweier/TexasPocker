"""Add missing columns to games and game_players

Revision ID: 002
Revises: 001
Create Date: 2026-04-13

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add missing columns to games table
    op.add_column('games', sa.Column('hand_no', sa.Integer(), nullable=False, default=1))
    op.add_column('games', sa.Column('ante', sa.Integer(), nullable=False, default=0))
    op.add_column('games', sa.Column('deck_seed', sa.String(100), nullable=True))
    op.add_column('games', sa.Column('main_pot_amount', sa.BigInteger(), nullable=False, default=0))
    op.add_column('games', sa.Column('side_pots', postgresql.JSON(), nullable=False, server_default='[]'))
    op.add_column('games', sa.Column('burn_cards', postgresql.JSON(), nullable=False, server_default='[]'))
    op.add_column('games', sa.Column('current_bet_amount', sa.BigInteger(), nullable=False, default=0))
    op.add_column('games', sa.Column('action_seat_no', sa.Integer(), nullable=True))
    op.add_column('games', sa.Column('action_deadline_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('games', sa.Column('state_snapshot', postgresql.JSON(), nullable=False, server_default='{}'))
    
    # Update existing rows with default values
    op.execute("UPDATE games SET hand_no = 1 WHERE hand_no IS NULL")
    op.execute("UPDATE games SET ante = 0 WHERE ante IS NULL")
    op.execute("UPDATE games SET main_pot_amount = 0 WHERE main_pot_amount IS NULL")
    op.execute("UPDATE games SET side_pots = '[]' WHERE side_pots IS NULL")
    op.execute("UPDATE games SET burn_cards = '[]' WHERE burn_cards IS NULL")
    op.execute("UPDATE games SET current_bet_amount = 0 WHERE current_bet_amount IS NULL")
    op.execute("UPDATE games SET state_snapshot = '{}' WHERE state_snapshot IS NULL")
    
    # Add missing columns to game_players table
    op.add_column('game_players', sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('users.id'), nullable=True))
    op.add_column('game_players', sa.Column('ai_character_id', sa.BigInteger(), sa.ForeignKey('ai_characters.id'), nullable=True))
    op.add_column('game_players', sa.Column('hole_cards', postgresql.JSON(), nullable=False, server_default='[]'))
    op.add_column('game_players', sa.Column('stack_before', sa.BigInteger(), nullable=False, default=0))
    op.add_column('game_players', sa.Column('stack_after', sa.BigInteger(), nullable=True))
    op.add_column('game_players', sa.Column('current_round_bet', sa.BigInteger(), nullable=False, default=0))
    op.add_column('game_players', sa.Column('total_bet_amount', sa.BigInteger(), nullable=False, default=0))
    op.add_column('game_players', sa.Column('is_eliminated', sa.Boolean(), nullable=False, default=False))
    op.add_column('game_players', sa.Column('showdown_cards', postgresql.JSON(), nullable=False, server_default='[]'))
    op.add_column('game_players', sa.Column('hand_rank', sa.String(50), nullable=True))
    op.add_column('game_players', sa.Column('hand_score', sa.BigInteger(), nullable=True))
    op.add_column('game_players', sa.Column('finish_place', sa.Integer(), nullable=True))
    op.add_column('game_players', sa.Column('result', sa.String(20), nullable=True))
    op.add_column('game_players', sa.Column('profit_amount', sa.BigInteger(), nullable=False, default=0))
    
    # Update existing rows with default values
    op.execute("UPDATE game_players SET hole_cards = '[]' WHERE hole_cards IS NULL")
    op.execute("UPDATE game_players SET stack_before = 0 WHERE stack_before IS NULL")
    op.execute("UPDATE game_players SET current_round_bet = 0 WHERE current_round_bet IS NULL")
    op.execute("UPDATE game_players SET total_bet_amount = 0 WHERE total_bet_amount IS NULL")
    op.execute("UPDATE game_players SET showdown_cards = '[]' WHERE showdown_cards IS NULL")
    op.execute("UPDATE game_players SET profit_amount = 0 WHERE profit_amount IS NULL")
    
    # Add columns to game_actions table
    op.add_column('game_actions', sa.Column('actor_type', sa.String(10), nullable=False, server_default="'player'"))
    op.add_column('game_actions', sa.Column('phase', sa.String(20), nullable=False))
    op.add_column('game_actions', sa.Column('action_no', sa.Integer(), nullable=False, default=0))
    op.add_column('game_actions', sa.Column('request_id', sa.String(64), nullable=True))
    op.add_column('game_actions', sa.Column('extra', postgresql.JSON(), nullable=False, server_default='{}'))
    
    op.execute("UPDATE game_actions SET actor_type = 'player' WHERE actor_type IS NULL")
    op.execute("UPDATE game_actions SET action_no = 0 WHERE action_no IS NULL")
    op.execute("UPDATE game_actions SET extra = '{}' WHERE extra IS NULL")
    
    # Add columns to game_results table
    op.add_column('game_results', sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('users.id'), nullable=True))
    op.add_column('game_results', sa.Column('ai_character_id', sa.BigInteger(), sa.ForeignKey('ai_characters.id'), nullable=True))
    op.add_column('game_results', sa.Column('rank_place', sa.Integer(), nullable=False, default=0))
    op.add_column('game_results', sa.Column('win_chips', sa.BigInteger(), nullable=False, default=0))
    op.add_column('game_results', sa.Column('lose_chips', sa.BigInteger(), nullable=False, default=0))
    op.add_column('game_results', sa.Column('rating_change', sa.Integer(), nullable=False, default=0))
    op.add_column('game_results', sa.Column('settlement_detail', postgresql.JSON(), nullable=False, server_default='{}'))
    op.add_column('game_results', sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    
    op.execute("UPDATE game_results SET rank_place = 0 WHERE rank_place IS NULL")
    op.execute("UPDATE game_results SET win_chips = 0 WHERE win_chips IS NULL")
    op.execute("UPDATE game_results SET lose_chips = 0 WHERE lose_chips IS NULL")
    op.execute("UPDATE game_results SET rating_change = 0 WHERE rating_change IS NULL")
    op.execute("UPDATE game_results SET settlement_detail = '{}' WHERE settlement_detail IS NULL")


def downgrade() -> None:
    # Remove columns from game_results
    op.drop_column('game_results', 'created_at')
    op.drop_column('game_results', 'settlement_detail')
    op.drop_column('game_results', 'rating_change')
    op.drop_column('game_results', 'lose_chips')
    op.drop_column('game_results', 'win_chips')
    op.drop_column('game_results', 'rank_place')
    op.drop_column('game_results', 'ai_character_id')
    op.drop_column('game_results', 'user_id')
    
    # Remove columns from game_actions
    op.drop_column('game_actions', 'extra')
    op.drop_column('game_actions', 'request_id')
    op.drop_column('game_actions', 'action_no')
    op.drop_column('game_actions', 'phase')
    op.drop_column('game_actions', 'actor_type')
    
    # Remove columns from game_players
    op.drop_column('game_players', 'profit_amount')
    op.drop_column('game_players', 'result')
    op.drop_column('game_players', 'finish_place')
    op.drop_column('game_players', 'hand_score')
    op.drop_column('game_players', 'hand_rank')
    op.drop_column('game_players', 'showdown_cards')
    op.drop_column('game_players', 'is_eliminated')
    op.drop_column('game_players', 'total_bet_amount')
    op.drop_column('game_players', 'current_round_bet')
    op.drop_column('game_players', 'stack_after')
    op.drop_column('game_players', 'stack_before')
    op.drop_column('game_players', 'hole_cards')
    op.drop_column('game_players', 'ai_character_id')
    op.drop_column('game_players', 'user_id')
    
    # Remove columns from games
    op.drop_column('games', 'state_snapshot')
    op.drop_column('games', 'action_deadline_at')
    op.drop_column('games', 'action_seat_no')
    op.drop_column('games', 'current_bet_amount')
    op.drop_column('games', 'burn_cards')
    op.drop_column('games', 'side_pots')
    op.drop_column('games', 'main_pot_amount')
    op.drop_column('games', 'deck_seed')
    op.drop_column('games', 'ante')
    op.drop_column('games', 'hand_no')
