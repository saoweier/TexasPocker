"""Initial migration - create all tables

Revision ID: 001
Revises: 
Create Date: 2024-01-01

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create users table
    op.create_table(
        'users',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('email', sa.String(255), unique=True, nullable=False),
        sa.Column('username', sa.String(50), unique=True, nullable=False),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('is_email_verified', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('is_superuser', sa.Boolean(), nullable=False, default=False),
        sa.Column('display_avatar_file_id', sa.BigInteger(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_users_email_username', 'users', ['email', 'username'])
    
    # Create user_sessions table
    op.create_table(
        'user_sessions',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('refresh_token_hash', sa.String(255), nullable=False),
        sa.Column('user_agent', sa.String(500), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('is_revoked', sa.Boolean(), nullable=False, default=False),
    )
    op.create_index('ix_user_sessions_user_id', 'user_sessions', ['user_id'])
    
    # Create files table
    op.create_table(
        'files',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('original_filename', sa.String(255), nullable=False),
        sa.Column('stored_filename', sa.String(255), unique=True, nullable=False),
        sa.Column('file_path', sa.String(500), nullable=False),
        sa.Column('mime_type', sa.String(100), nullable=False),
        sa.Column('file_size_bytes', sa.BigInteger(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_files_user_id', 'files', ['user_id'])
    
    # Create email_verifications table
    op.create_table(
        'email_verifications',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('code', sa.String(6), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('code_type', sa.String(20), nullable=False, default='register'),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('is_used', sa.Boolean(), nullable=False, default=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_email_verifications_user_code', 'email_verifications', ['user_id', 'code'])
    op.create_index('ix_email_verifications_email_code', 'email_verifications', ['email', 'code'])
    
    # Create ai_characters table
    op.create_table(
        'ai_characters',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('code', sa.String(50), unique=True, nullable=False),
        sa.Column('name', sa.String(50), nullable=False),
        sa.Column('avatar_file_id', sa.BigInteger(), sa.ForeignKey('files.id'), nullable=True),
        sa.Column('portrait_file_id', sa.BigInteger(), sa.ForeignKey('files.id'), nullable=True),
        sa.Column('title', sa.String(100), nullable=True),
        sa.Column('rarity', sa.String(20), nullable=False, default='normal'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('world_view', sa.String(100), nullable=True),
        sa.Column('personality_tags', postgresql.JSON(), nullable=False, default=[]),
        sa.Column('speech_style', postgresql.JSON(), nullable=False, default={}),
        sa.Column('strategy_profile', postgresql.JSON(), nullable=False, default={}),
        sa.Column('rating', sa.Integer(), nullable=False, default=1200),
        sa.Column('chips', sa.BigInteger(), nullable=False, default=10000),
        sa.Column('total_games', sa.Integer(), nullable=False, default=0),
        sa.Column('wins', sa.Integer(), nullable=False, default=0),
        sa.Column('difficulty', sa.Integer(), nullable=False, default=1),
        sa.Column('enabled', sa.Boolean(), nullable=False, default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_ai_characters_code', 'ai_characters', ['code'])
    
    # Create ai_dialogues table
    op.create_table(
        'ai_dialogues',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('ai_character_id', sa.BigInteger(), sa.ForeignKey('ai_characters.id'), nullable=False),
        sa.Column('scene', sa.String(50), nullable=False),
        sa.Column('mood', sa.String(30), nullable=True),
        sa.Column('content', sa.String(255), nullable=False),
        sa.Column('weight', sa.Integer(), nullable=False, default=1),
        sa.Column('enabled', sa.Boolean(), nullable=False, default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_ai_dialogues_character_id', 'ai_dialogues', ['ai_character_id'])
    
    # Create rooms table
    op.create_table(
        'rooms',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('room_code', sa.String(12), unique=True, nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('owner_user_id', sa.BigInteger(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('room_type', sa.String(20), nullable=False),
        sa.Column('max_players', sa.Integer(), nullable=False),
        sa.Column('min_players_to_start', sa.Integer(), nullable=False, default=2),
        sa.Column('small_blind', sa.Integer(), nullable=False),
        sa.Column('big_blind', sa.Integer(), nullable=False),
        sa.Column('initial_stack', sa.Integer(), nullable=False),
        sa.Column('turn_time_limit_sec', sa.Integer(), nullable=False, default=20),
        sa.Column('allow_mid_join', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_public', sa.Boolean(), nullable=False, default=True),
        sa.Column('password_hash', sa.String(255), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, default='waiting'),
        sa.Column('current_game_id', sa.BigInteger(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False, default=0),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_rooms_room_code', 'rooms', ['room_code'])
    op.create_index('ix_rooms_owner_status', 'rooms', ['owner_user_id', 'status'])
    
    # Create room_players table
    op.create_table(
        'room_players',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('room_id', sa.BigInteger(), sa.ForeignKey('rooms.id'), nullable=False),
        sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('ai_character_id', sa.BigInteger(), sa.ForeignKey('ai_characters.id'), nullable=True),
        sa.Column('seat_no', sa.Integer(), nullable=False),
        sa.Column('display_name', sa.String(50), nullable=False),
        sa.Column('display_avatar_file_id', sa.BigInteger(), nullable=True),
        sa.Column('is_owner', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_ready', sa.Boolean(), nullable=False, default=False),
        sa.Column('join_source', sa.String(20), nullable=False, default='manual'),
        sa.Column('joined_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('left_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, default='active'),
    )
    op.create_index('ix_room_players_room_seat', 'room_players', ['room_id', 'seat_no'])
    
    # Create games table
    op.create_table(
        'games',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('room_id', sa.BigInteger(), sa.ForeignKey('rooms.id'), nullable=False),
        sa.Column('dealer_seat_no', sa.Integer(), nullable=False),
        sa.Column('small_blind', sa.Integer(), nullable=False),
        sa.Column('big_blind', sa.Integer(), nullable=False),
        sa.Column('phase', sa.String(20), nullable=False),
        sa.Column('pot_amount', sa.BigInteger(), nullable=False, default=0),
        sa.Column('board_cards', postgresql.JSON(), nullable=False, default=[]),
        sa.Column('status', sa.String(20), nullable=False, default='active'),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_games_room_id', 'games', ['room_id'])
    
    # Create game_players table
    op.create_table(
        'game_players',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('game_id', sa.BigInteger(), sa.ForeignKey('games.id'), nullable=False),
        sa.Column('room_player_id', sa.BigInteger(), sa.ForeignKey('room_players.id'), nullable=True),
        sa.Column('seat_no', sa.Integer(), nullable=False),
        sa.Column('display_name', sa.String(50), nullable=False),
        sa.Column('hole_cards', postgresql.JSON(), nullable=False, default=[]),
        sa.Column('stack', sa.BigInteger(), nullable=False),
        sa.Column('current_bet', sa.BigInteger(), nullable=False, default=0),
        sa.Column('total_bet', sa.BigInteger(), nullable=False, default=0),
        sa.Column('is_folded', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_all_in', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_connected', sa.Boolean(), nullable=False, default=True),
    )
    op.create_index('ix_game_players_game_seat', 'game_players', ['game_id', 'seat_no'])
    
    # Create game_actions table
    op.create_table(
        'game_actions',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('game_id', sa.BigInteger(), sa.ForeignKey('games.id'), nullable=False),
        sa.Column('seat_no', sa.Integer(), nullable=False),
        sa.Column('action_type', sa.String(20), nullable=False),
        sa.Column('amount', sa.BigInteger(), nullable=False, default=0),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_game_actions_game_id', 'game_actions', ['game_id'])
    
    # Create game_results table
    op.create_table(
        'game_results',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('game_id', sa.BigInteger(), sa.ForeignKey('games.id'), nullable=False),
        sa.Column('seat_no', sa.Integer(), nullable=False),
        sa.Column('final_stack', sa.BigInteger(), nullable=False),
        sa.Column('is_winner', sa.Boolean(), nullable=False, default=False),
        sa.Column('hand_rank', sa.Integer(), nullable=False, default=0),
        sa.Column('hand_name', sa.String(50), nullable=True),
    )
    op.create_index('ix_game_results_game_id', 'game_results', ['game_id'])


def downgrade() -> None:
    op.drop_table('game_results')
    op.drop_table('game_actions')
    op.drop_table('game_players')
    op.drop_table('games')
    op.drop_table('room_players')
    op.drop_table('rooms')
    op.drop_table('ai_dialogues')
    op.drop_table('ai_characters')
    op.drop_table('email_verifications')
    op.drop_table('files')
    op.drop_table('user_sessions')
    op.drop_table('users')
