"""players: anonymous returning participants linked to sessions

Revision ID: 0003_players
Revises: 0002_admin_tables
Create Date: 2026-12-04
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_players"
down_revision: str | None = "0002_admin_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "players",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("nickname", sa.String(length=32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.add_column("sessions", sa.Column("player_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_sessions_player_id",
        "sessions",
        "players",
        ["player_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_sessions_player_id", "sessions", ["player_id"])


def downgrade() -> None:
    op.drop_index("ix_sessions_player_id", table_name="sessions")
    op.drop_constraint("fk_sessions_player_id", "sessions", type_="foreignkey")
    op.drop_column("sessions", "player_id")
    op.drop_table("players")
