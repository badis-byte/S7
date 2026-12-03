"""Protected administrator API (spec PART 12).

Every route is gated by :func:`require_admin`. Nothing here is public: it exposes
the answer keys, the raw handwriting samples and the dataset export.
"""

from __future__ import annotations

import io
import json
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from app.api.v1.dependencies import require_admin
from app.content import CATEGORY_BY_SLUG
from app.core.config import get_settings
from app.db.models import (
    AnswerSubmission,
    CampaignSetting,
    DigitSample,
    LabelSource,
    Question,
    SampleAudit,
    SampleStatus,
)
from app.db.models import Session as SessionModel
from app.db.session import get_db
from app.schemas import (
    CampaignSettingsRead,
    CampaignSettingsUpdate,
    DailyCount,
    DashboardRead,
    QuestionAdmin,
    QuestionCount,
    QuestionUpsert,
    SampleListRead,
    SampleRead,
    SampleUpdateRequest,
)
from app.services.campaign import get_campaign_settings
from app.services.export import EXPORT_SCOPES, build_export_zip
from app.services.storage import get_storage

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


# --------------------------------------------------------------------------- helpers


def _sample_read(sample: DigitSample) -> SampleRead:
    return SampleRead(
        id=sample.id,
        session_id=sample.session_id,
        question_id=sample.question_id,
        digit_position=sample.digit_position,
        original_image_url=sample.original_image_path,
        processed_image_url=sample.processed_image_path,
        model_prediction=sample.model_prediction,
        model_confidence=sample.model_confidence,
        confirmed_label=sample.confirmed_label,
        label_source=sample.label_source,
        model_version=sample.model_version,
        device_type=sample.device_type,
        input_method=sample.input_method,
        canvas_width=sample.canvas_width,
        canvas_height=sample.canvas_height,
        sample_status=sample.sample_status,
        consent_status=sample.consent_status,
        created_at=sample.created_at,
    )


def _validate_question(payload: QuestionUpsert) -> None:
    if payload.category not in CATEGORY_BY_SLUG:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "unknown category")
    if not payload.correct_answer.isdigit():
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "correct_answer must be a non-negative integer"
        )
    if len(payload.correct_answer) != payload.expected_digit_count:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "expected_digit_count must match the number of digits in the answer",
        )


def _apply_question(question: Question, payload: QuestionUpsert) -> None:
    accepted = list(dict.fromkeys([payload.correct_answer, *payload.accepted_answers]))
    question.title = payload.title
    question.prompt = payload.prompt
    question.category = payload.category
    question.difficulty = payload.difficulty
    question.question_type = "single_digit" if payload.expected_digit_count == 1 else "multi_digit"
    question.correct_answer = payload.correct_answer
    question.accepted_answers = json.dumps(accepted)
    question.expected_digit_count = payload.expected_digit_count
    question.explanation = payload.explanation
    question.hint = payload.hint
    question.image_path = payload.image_path
    question.source_reference = payload.source_reference
    question.is_active = payload.is_active
    question.display_order = payload.display_order


# --------------------------------------------------------------------------- dashboard


@router.get("/dashboard", response_model=DashboardRead)
def dashboard(db: DbSession = Depends(get_db)) -> DashboardRead:
    settings = get_settings()

    total_sessions = db.scalar(select(func.count()).select_from(SessionModel)) or 0
    completed = (
        db.scalar(
            select(func.count()).select_from(SessionModel).where(SessionModel.completed_at.is_not(None))
        )
        or 0
    )
    answered = db.scalar(select(func.count()).select_from(AnswerSubmission)) or 0
    total_samples = db.scalar(select(func.count()).select_from(DigitSample)) or 0
    confirmed = (
        db.scalar(
            select(func.count()).select_from(DigitSample).where(DigitSample.confirmed_label.is_not(None))
        )
        or 0
    )

    def _status_count(value: str) -> int:
        return (
            db.scalar(
                select(func.count()).select_from(DigitSample).where(DigitSample.sample_status == value)
            )
            or 0
        )

    avg_score = db.scalar(select(func.avg(SessionModel.total_score))) or 0.0
    completion_rate = round(completed / total_sessions * 100, 2) if total_sessions else 0.0

    def _distribution(column) -> dict[str, int]:
        rows = db.execute(
            select(column, func.count()).group_by(column).order_by(func.count().desc())
        ).all()
        return {(str(key) if key is not None else "unknown"): count for key, count in rows}

    per_digit = {str(d): 0 for d in range(10)}
    digit_rows = db.execute(
        select(DigitSample.confirmed_label, func.count())
        .where(DigitSample.confirmed_label.is_not(None))
        .group_by(DigitSample.confirmed_label)
    ).all()
    for label, count in digit_rows:
        per_digit[str(label)] = count

    category_rows = db.execute(
        select(Question.category, func.count())
        .join(DigitSample, DigitSample.question_id == Question.id)
        .group_by(Question.category)
    ).all()
    per_category = {category: count for category, count in category_rows}

    question_rows = db.execute(
        select(Question.id, Question.title, func.count())
        .join(DigitSample, DigitSample.question_id == Question.id)
        .group_by(Question.id, Question.title)
        .order_by(func.count().desc())
        .limit(50)
    ).all()
    per_question = [
        QuestionCount(question_id=qid, title=title, count=count)
        for qid, title, count in question_rows
    ]

    day_expr = func.date(SessionModel.started_at)
    daily_rows = db.execute(
        select(day_expr, func.count()).group_by(day_expr).order_by(day_expr)
    ).all()
    daily = [DailyCount(date=str(day), count=count) for day, count in daily_rows]

    # Recognition accuracy on samples a human confirmed.
    comparable = (
        db.scalar(
            select(func.count())
            .select_from(DigitSample)
            .where(
                DigitSample.confirmed_label.is_not(None),
                DigitSample.model_prediction.is_not(None),
            )
        )
        or 0
    )
    matches = (
        db.scalar(
            select(func.count())
            .select_from(DigitSample)
            .where(DigitSample.confirmed_label == DigitSample.model_prediction)
        )
        or 0
    )
    recognition_accuracy = round(matches / comparable * 100, 2) if comparable else None

    dev_stub = settings.MODEL_DEV_STUB or settings.MODEL_PROVIDER.lower() == "stub"

    return DashboardRead(
        total_participants=total_sessions,
        completed_sessions=completed,
        total_questions_answered=answered,
        total_samples=total_samples,
        confirmed_samples=confirmed,
        unverified_samples=_status_count(SampleStatus.UNVERIFIED),
        rejected_samples=_status_count(SampleStatus.REJECTED),
        average_score=round(float(avg_score), 2),
        completion_rate=completion_rate,
        samples_per_digit=per_digit,
        samples_per_category=per_category,
        samples_per_question=per_question,
        device_distribution=_distribution(DigitSample.device_type),
        input_method_distribution=_distribution(DigitSample.input_method),
        daily_participation=daily,
        recognition_accuracy=recognition_accuracy,
        model_provider="stub-dev" if dev_stub else settings.MODEL_PROVIDER,
        model_version=settings.MODEL_VERSION,
        model_dev_stub=dev_stub,
    )


# --------------------------------------------------------------------------- samples


@router.get("/samples", response_model=SampleListRead)
def list_samples(
    digit: int | None = Query(default=None, ge=0, le=9),
    sample_status: str | None = Query(default=None),
    question_id: str | None = Query(default=None),
    category: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: DbSession = Depends(get_db),
) -> SampleListRead:
    base = select(DigitSample)
    if category:
        base = base.join(Question, Question.id == DigitSample.question_id).where(
            Question.category == category
        )
    if digit is not None:
        base = base.where(DigitSample.confirmed_label == digit)
    if sample_status:
        base = base.where(DigitSample.sample_status == sample_status)
    if question_id:
        base = base.where(DigitSample.question_id == question_id)

    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    items = db.scalars(
        base.order_by(DigitSample.created_at.desc()).limit(limit).offset(offset)
    ).all()
    return SampleListRead(total=total, items=[_sample_read(s) for s in items])


@router.get("/samples/{sample_id}", response_model=SampleRead)
def get_sample(sample_id: uuid.UUID, db: DbSession = Depends(get_db)) -> SampleRead:
    sample = db.get(DigitSample, sample_id)
    if sample is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown sample")
    return _sample_read(sample)


@router.patch("/samples/{sample_id}", response_model=SampleRead)
def update_sample(
    sample_id: uuid.UUID, payload: SampleUpdateRequest, db: DbSession = Depends(get_db)
) -> SampleRead:
    sample = db.get(DigitSample, sample_id)
    if sample is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown sample")

    previous_status = sample.sample_status
    previous_label = sample.confirmed_label
    action: str | None = None

    if payload.sample_status is not None and payload.sample_status != sample.sample_status:
        sample.sample_status = payload.sample_status
        action = {"rejected": "reject", "flagged": "flag", "accepted": "accept"}.get(
            payload.sample_status, "update"
        )
    if payload.confirmed_label is not None and payload.confirmed_label != sample.confirmed_label:
        sample.confirmed_label = payload.confirmed_label
        sample.label_source = LabelSource.MANUALLY_VERIFIED
        action = "relabel"

    if action is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "no changes supplied")

    db.add(
        SampleAudit(
            sample_id=sample.id,
            action=action,
            previous_status=previous_status,
            new_status=sample.sample_status,
            previous_label=previous_label,
            new_label=sample.confirmed_label,
            note=payload.note,
        )
    )
    db.commit()
    db.refresh(sample)
    return _sample_read(sample)


@router.get("/samples/{sample_id}/audit")
def sample_audit(sample_id: uuid.UUID, db: DbSession = Depends(get_db)) -> list[dict]:
    rows = db.scalars(
        select(SampleAudit)
        .where(SampleAudit.sample_id == sample_id)
        .order_by(SampleAudit.created_at.desc())
    ).all()
    return [
        {
            "id": str(row.id),
            "action": row.action,
            "previous_status": row.previous_status,
            "new_status": row.new_status,
            "previous_label": row.previous_label,
            "new_label": row.new_label,
            "note": row.note,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]


# --------------------------------------------------------------------------- questions


@router.get("/questions", response_model=list[QuestionAdmin])
def list_questions(db: DbSession = Depends(get_db)) -> list[Question]:
    return list(
        db.scalars(select(Question).order_by(Question.display_order, Question.id)).all()
    )


@router.post("/questions", response_model=QuestionAdmin, status_code=status.HTTP_201_CREATED)
def create_question(payload: QuestionUpsert, db: DbSession = Depends(get_db)) -> Question:
    _validate_question(payload)
    question_id = (payload.id or f"Q{uuid.uuid4().hex[:6].upper()}").strip()
    if db.get(Question, question_id) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "question id already exists")
    question = Question(id=question_id)
    _apply_question(question, payload)
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


@router.patch("/questions/{question_id}", response_model=QuestionAdmin)
def update_question(
    question_id: str, payload: QuestionUpsert, db: DbSession = Depends(get_db)
) -> Question:
    question = db.get(Question, question_id)
    if question is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown question")
    _validate_question(payload)
    _apply_question(question, payload)
    db.commit()
    db.refresh(question)
    return question


@router.post("/questions/{question_id}/image", response_model=QuestionAdmin)
async def upload_question_image(
    question_id: str, file: UploadFile = File(...), db: DbSession = Depends(get_db)
) -> Question:
    question = db.get(Question, question_id)
    if question is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown question")
    if file.content_type not in {"image/png", "image/jpeg", "image/svg+xml", "image/webp"}:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "unsupported image type")

    data = await file.read()
    extension = {"image/png": ".png", "image/jpeg": ".jpg", "image/svg+xml": ".svg", "image/webp": ".webp"}[
        file.content_type
    ]
    url = get_storage().save(f"questions/{question_id}{extension}", data, file.content_type)
    question.image_path = url
    db.commit()
    db.refresh(question)
    return question


# --------------------------------------------------------------------------- campaign


@router.get("/campaign", response_model=CampaignSettingsRead)
def read_campaign(db: DbSession = Depends(get_db)) -> CampaignSetting:
    return get_campaign_settings(db)


@router.put("/campaign", response_model=CampaignSettingsRead)
def update_campaign(
    payload: CampaignSettingsUpdate, db: DbSession = Depends(get_db)
) -> CampaignSetting:
    row = get_campaign_settings(db)
    if payload.participation_open is not None:
        row.participation_open = payload.participation_open
    if payload.leaderboard_enabled is not None:
        row.leaderboard_enabled = payload.leaderboard_enabled
    if payload.sample_target is not None:
        row.sample_target = payload.sample_target
    db.commit()
    db.refresh(row)
    return row


# --------------------------------------------------------------------------- export


@router.get("/export")
def export_dataset(
    scope: str = Query(default="all"),
    digit: int | None = Query(default=None, ge=0, le=9),
    question_id: str | None = Query(default=None),
    category: str | None = Query(default=None),
    db: DbSession = Depends(get_db),
) -> StreamingResponse:
    if scope not in EXPORT_SCOPES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"scope must be one of {sorted(EXPORT_SCOPES)}")
    data = build_export_zip(
        db, scope=scope, digit=digit, question_id=question_id, category=category
    )
    filename = f"brainverse-dataset-{scope}.zip"
    return StreamingResponse(
        io.BytesIO(data),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
