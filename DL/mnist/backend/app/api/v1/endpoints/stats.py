"""Public campaign statistics — real database values only, never invented."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from app.db.models import DigitSample, Question
from app.db.models import Session as SessionModel
from app.db.session import get_db

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/public")
def public_stats(db: DbSession = Depends(get_db)) -> dict:
    total_sessions = db.scalar(select(func.count()).select_from(SessionModel)) or 0
    completed_sessions = (
        db.scalar(
            select(func.count()).select_from(SessionModel).where(SessionModel.completed_at.is_not(None))
        )
        or 0
    )
    total_questions = db.scalar(select(func.count()).select_from(Question)) or 0
    total_samples = db.scalar(select(func.count()).select_from(DigitSample)) or 0
    confirmed_samples = (
        db.scalar(
            select(func.count())
            .select_from(DigitSample)
            .where(DigitSample.confirmed_label.is_not(None))
        )
        or 0
    )

    distribution = {str(digit): 0 for digit in range(10)}
    rows = db.execute(
        select(DigitSample.confirmed_label, func.count())
        .where(DigitSample.confirmed_label.is_not(None))
        .group_by(DigitSample.confirmed_label)
    ).all()
    for label, count in rows:
        distribution[str(label)] = count

    return {
        "total_sessions": total_sessions,
        "completed_sessions": completed_sessions,
        "total_questions_in_bank": total_questions,
        "total_samples": total_samples,
        "confirmed_samples": confirmed_samples,
        "digit_distribution": distribution,
    }
