"""Public leaderboard (spec PART 9.2). Pseudonymous and read-only."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session as DbSession

from app.core.config import get_settings
from app.db.session import get_db
from app.schemas import LeaderboardEntry, LeaderboardRead
from app.services.campaign import get_campaign_settings
from app.services.leaderboard import list_entries

router = APIRouter(tags=["leaderboard"])


@router.get("/leaderboard", response_model=LeaderboardRead)
def leaderboard(
    limit: int = Query(default=50, ge=1, le=200), db: DbSession = Depends(get_db)
) -> LeaderboardRead:
    settings = get_settings()
    if not settings.LEADERBOARD_ENABLED or not get_campaign_settings(db).leaderboard_enabled:
        return LeaderboardRead(leaderboard_enabled=False, entries=[])

    rows = list_entries(db, limit)

    entries = [
        LeaderboardEntry(
            rank=position,
            entry_id=row.entry_id,
            nickname=row.nickname,
            total_score=int(row.total_score),
            correct_answers=int(row.correct_answers),
            total_questions=int(row.total_questions),
            completion_time=row.completion_time,
            accuracy=(
                round(row.correct_answers / row.total_questions * 100, 2)
                if row.total_questions
                else 0.0
            ),
        )
        for position, row in enumerate(rows, start=1)
    ]
    return LeaderboardRead(leaderboard_enabled=True, entries=entries)
