"""Answer submission: reconstruct, evaluate and score entirely on the server."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.db.models import AnswerSubmission, DigitSample, LabelSource, Question, SampleStatus
from app.db.models import Session as SessionModel
from app.db.session import get_db
from app.schemas import AnswerResult, AnswerSubmitRequest
from app.services.scoring import (
    accepted_answers,
    compute_points,
    is_correct_answer,
    reconstruct_answer,
)

router = APIRouter(tags=["answers"])


@router.post("/answers", response_model=AnswerResult)
def submit_answer(
    payload: AnswerSubmitRequest, db: DbSession = Depends(get_db)
) -> AnswerResult:
    session = db.get(SessionModel, payload.session_id)
    if session is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown session_id")
    question = db.get(Question, payload.question_id)
    if question is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown question_id")

    already = db.scalars(
        select(AnswerSubmission).where(
            AnswerSubmission.session_id == session.id,
            AnswerSubmission.question_id == question.id,
        )
    ).first()
    if already is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "question already answered in this session")

    # Load and verify any stored samples referenced by the submission.
    samples: dict[uuid.UUID, DigitSample] = {}
    sample_ids = [d.sample_id for d in payload.digits if d.sample_id is not None]
    if sample_ids:
        rows = db.scalars(select(DigitSample).where(DigitSample.id.in_(sample_ids))).all()
        for row in rows:
            if row.session_id != session.id or row.question_id != question.id:
                raise HTTPException(
                    status.HTTP_400_BAD_REQUEST, "sample does not belong to this session/question"
                )
            samples[row.id] = row

    labels_by_position = {d.position: d.confirmed_label for d in payload.digits}
    confirmed_answer = reconstruct_answer(labels_by_position)

    recognized_parts: list[str] = []
    for digit in sorted(payload.digits, key=lambda d: d.position):
        sample = samples.get(digit.sample_id) if digit.sample_id else None
        if sample is not None and sample.model_prediction is not None:
            recognized_parts.append(str(sample.model_prediction))
        else:
            recognized_parts.append(str(digit.confirmed_label))
    recognized_answer = "".join(recognized_parts)

    correct = is_correct_answer(question, confirmed_answer)
    points = compute_points(question, correct, payload.hint_used)

    submission = AnswerSubmission(
        session_id=session.id,
        question_id=question.id,
        recognized_answer=recognized_answer,
        confirmed_answer=confirmed_answer,
        is_correct=correct,
        points_awarded=points,
        time_taken=payload.time_taken,
        hint_used=payload.hint_used,
    )
    db.add(submission)
    db.flush()

    for digit in payload.digits:
        sample = samples.get(digit.sample_id) if digit.sample_id else None
        if sample is None:
            continue
        sample.confirmed_label = digit.confirmed_label
        if sample.model_prediction is not None and sample.model_prediction != digit.confirmed_label:
            sample.label_source = LabelSource.USER_CORRECTED_MODEL
        else:
            sample.label_source = LabelSource.USER_CONFIRMED_MODEL
        sample.sample_status = SampleStatus.ACCEPTED
        sample.answer_submission_id = submission.id

    session.total_questions += 1
    if correct:
        session.correct_answers += 1
    session.total_score += points
    session.accuracy = round(session.correct_answers / session.total_questions * 100, 2)

    db.commit()
    db.refresh(session)

    return AnswerResult(
        question_id=question.id,
        recognized_answer=recognized_answer,
        confirmed_answer=confirmed_answer,
        is_correct=correct,
        points_awarded=points,
        correct_answer=question.correct_answer,
        accepted_answers=accepted_answers(question),
        explanation=question.explanation,
        session_total_score=session.total_score,
        session_correct_answers=session.correct_answers,
        session_total_questions=session.total_questions,
        accuracy=session.accuracy,
    )
