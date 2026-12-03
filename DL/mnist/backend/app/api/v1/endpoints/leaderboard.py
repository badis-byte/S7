"""Public leaderboard (spec PART 9.2). Pseudonymous and read-only."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.core.config import get_settings
from app.db.models import Session as SessionModel
from app.db.session import get_db
from app.schemas import LeaderboardEntry, LeaderboardRead
from app.services.campaign import get_campaign_settings
from app.services.leaderboard import RANK_ORDER, eligible_conditions

router = APIRouter(tags=["leaderboard"])


@router.get("/leaderboard", response_model=LeaderboardRead)
def leaderboard(
    limit: int = Query(default=50, ge=1, le=200), db: DbSession = Depends(get_db)
) -> LeaderboardRead:
    settings = get_settings()
    if not settings.LEADERBOARD_ENABLED or not get_campaign_settings(db).leaderboard_enabled:
        return LeaderboardRead(leaderboard_enabled=False, entries=[])

    rows = db.scalars(
        select(SessionModel)
        .where(*eligible_conditions())
        .order_by(*RANK_ORDER)
        .limit(limit)
    ).all()

    entries = [
        LeaderboardEntry(
            rank=position,
            session_id=session.id,
            nickname=session.nickname,
            total_score=session.total_score,
            correct_answers=session.correct_answers,
            total_questions=session.total_questions,
            completion_time=session.completion_time,
            accuracy=session.accuracy,
        )
        for position, session in enumerate(rows, start=1)
    ]
    return LeaderboardRead(leaderboard_enabled=True, entries=entries)
