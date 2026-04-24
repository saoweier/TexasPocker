"""Add room-level player stack

Revision ID: 003
Revises: 002
Create Date: 2026-04-15

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "room_players",
        sa.Column("current_stack", sa.BigInteger(), nullable=False, server_default="0"),
    )
    op.execute(
        """
        update room_players rp
        set current_stack = r.initial_stack
        from rooms r
        where rp.room_id = r.id and rp.current_stack = 0
        """
    )


def downgrade() -> None:
    op.drop_column("room_players", "current_stack")
