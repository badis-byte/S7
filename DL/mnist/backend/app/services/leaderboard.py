"""Leaderboard ranking (spec PART 9).

Ranking is per participant, not per round. A returning player has every
completed round folded into a single row, so playing another category adds to
their totals (e.g. ``7/10``) instead of producing a second entry. A round that
was never tied to a player is ranked as its own single-round group.

Only completed, valid, opted-in rounds count. Ordering: total score, then
correct answers, then fastest completion, then first completion.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from app.db.models import Session as SessionModel

# A returning player is grouped by ``player_id``; a round without one stands alone.
GROUP_KEY = func.coalesce(SessionModel.player_id, SessionModel.id)


def eligible_conditions() -> tuple:
    return (
        SessionModel.completed_at.is_not(None),
        SessionModel.leaderboard_eligible.is_(True),
        SessionModel.total_questions > 0,
    )


def aggregated_entries():
    """One row per participant: totals summed across all of their eligible rounds."""
    return (
        select(
            GROUP_KEY.label("entry_id"),
            func.max(SessionModel.nickname).label("nickname"),
            func.coalesce(func.sum(SessionModel.total_score), 0).label("total_score"),
            func.coalesce(func.sum(SessionModel.correct_answers), 0).label("correct_answers"),
            func.coalesce(func.sum(SessionModel.total_questions), 0).label("total_questions"),
            func.min(SessionModel.completion_time).label("completion_time"),
            func.min(SessionModel.completed_at).label("first_completed_at"),
        )
        .where(*eligible_conditions())
        .group_by(GROUP_KEY)
        .subquery()
    )


def rank_order(agg) -> tuple:
    """Deterministic ordering over the aggregated participant rows."""
    return (
        agg.c.total_score.desc(),
        agg.c.correct_answers.desc(),
        agg.c.completion_time.asc().nulls_last(),
        agg.c.first_completed_at.asc(),
        agg.c.entry_id.asc(),
    )


def list_entries(db: DbSession, limit: int) -> list:
    """Top participants, highest first."""
    agg = aggregated_entries()
    return list(db.execute(select(agg).order_by(*rank_order(agg)).limit(limit)).all())


def rank_for_session(db: DbSession, session_id: uuid.UUID) -> int | None:
    """1-based position of a session's participant among eligible entries."""
    session = db.get(SessionModel, session_id)
    if session is None:
        return None
    key = session.player_id if session.player_id is not None else session.id

    agg = aggregated_entries()
    ranked = (
        select(
            agg.c.entry_id,
            func.row_number().over(order_by=rank_order(agg)).label("rank"),
        ).subquery()
    )
    row = db.execute(select(ranked.c.rank).where(ranked.c.entry_id == key)).first()
    return int(row[0]) if row is not None else None
