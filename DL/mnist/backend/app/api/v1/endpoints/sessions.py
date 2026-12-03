"""Session lifecycle endpoints (anonymous participation)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.db.models import AnswerSubmission, Player, Question
from app.db.models import Session as SessionModel
from app.db.session import get_db
from app.schemas import (
    QuestionResultRead,
    SessionCompleteRequest,
    SessionCreate,
    SessionRead,
    SessionResultsRead,
)
from app.services.leaderboard import rank_for_session
from app.services.scoring import completion_bonus

router = APIRouter(prefix="/sessions", tags=["sessions"])


def _get_session_or_404(db: DbSession, session_id: uuid.UUID) -> SessionModel:
    session = db.get(SessionModel, session_id)
    if session is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown session_id")
    return session


@router.post("", response_model=SessionRead, status_code=status.HTTP_201_CREATED)
def create_session(payload: SessionCreate, db: DbSession = Depends(get_db)) -> SessionModel:
    nickname = (payload.nickname or "").strip() or None
    session = SessionModel(
        nickname=nickname,
        device_type=payload.device_type,
        consent_status=payload.consent_status,
    )
    if payload.player_id is not None:
        player = db.get(Player, payload.player_id)
        if player is None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "unknown player_id")
        session.player_id = player.id
        player.last_seen_at = datetime.now(timezone.utc)
        # Keep the player's nickname in sync when this session provides one.
        if nickname:
            player.nickname = nickname
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("/{session_id}", response_model=SessionRead)
def get_session(session_id: uuid.UUID, db: DbSession = Depends(get_db)) -> SessionModel:
    return _get_session_or_404(db, session_id)


@router.post("/{session_id}/complete", response_model=SessionRead)
def complete_session(
    session_id: uuid.UUID,
    payload: SessionCompleteRequest,
    db: DbSession = Depends(get_db),
) -> SessionModel:
    session = _get_session_or_404(db, session_id)
    if session.completed_at is None:
        now = datetime.now(timezone.utc)
        session.completed_at = now
        session.completion_time = payload.completion_time
        session.leaderboard_eligible = bool(payload.leaderboard_eligible and session.consent_status is not None)
        if session.total_questions > 0:
            session.total_score += completion_bonus()
        if session.total_questions:
            session.accuracy = round(session.correct_answers / session.total_questions * 100, 2)
        db.commit()
        db.refresh(session)
    return session


@router.get("/{session_id}/results", response_model=SessionResultsRead)
def session_results(session_id: uuid.UUID, db: DbSession = Depends(get_db)) -> SessionResultsRead:
    """Per-question breakdown for a completed session (used by the share page)."""
    session = _get_session_or_404(db, session_id)
    rows = db.execute(
        select(AnswerSubmission, Question)
        .join(Question, Question.id == AnswerSubmission.question_id)
        .where(AnswerSubmission.session_id == session.id)
        .order_by(AnswerSubmission.submitted_at)
    ).all()

    results = [
        QuestionResultRead(
            question_id=question.id,
            title=question.title,
            category=question.category,
            difficulty=question.difficulty,
            confirmed_answer=submission.confirmed_answer,
            is_correct=submission.is_correct,
            points_awarded=submission.points_awarded,
            correct_answer=question.correct_answer,
            explanation=question.explanation,
            hint_used=submission.hint_used,
        )
        for submission, question in rows
    ]

    return SessionResultsRead(
        session=SessionRead.model_validate(session),
        nickname=session.nickname,
        rank=rank_for_session(db, session.id) if session.leaderboard_eligible else None,
        results=results,
    )
