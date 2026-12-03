"""Leaderboard ranking (spec PART 9).

Only completed, valid, opted-in sessions are ranked. Ordering: score, then
correct answers, then completion time (fastest first), then completion order.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from app.db.models import Session as SessionModel

# Deterministic ranking order shared by the listing and the single-session rank.
RANK_ORDER = (
    SessionModel.total_score.desc(),
    SessionModel.correct_answers.desc(),
    SessionModel.completion_time.asc().nulls_last(),
    SessionModel.completed_at.asc(),
    SessionModel.id.asc(),
)


def eligible_conditions() -> tuple:
    return (
        SessionModel.completed_at.is_not(None),
        SessionModel.leaderboard_eligible.is_(True),
        SessionModel.total_questions > 0,
    )


def rank_for_session(db: DbSession, session_id: uuid.UUID) -> int | None:
    """1-based position of a session among eligible entries, or None if unranked."""
    ranked = (
        select(
            SessionModel.id,
            func.row_number().over(order_by=RANK_ORDER).label("rank"),
        )
        .where(*eligible_conditions())
        .subquery()
    )
    row = db.execute(select(ranked.c.rank).where(ranked.c.id == session_id)).first()
    return int(row[0]) if row is not None else None
