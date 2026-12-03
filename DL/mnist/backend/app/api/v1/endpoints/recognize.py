"""Recognition endpoint.

Receives one independent image per digit, validates and preprocesses each canvas,
runs batch inference through the configured provider, and (only when the session
consented) persists the raw + processed samples with the prediction recorded
separately from any future confirmed label.
"""

from __future__ import annotations

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.core.config import get_settings
from app.db.models import DigitSample, LabelSource, Question, SampleStatus
from app.db.models import Session as SessionModel
from app.db.session import get_db
from app.schemas import DigitPrediction, RecognizeRequest, RecognizeResponse
from app.services.preprocessing import (
    PreprocessError,
    decode_base64_image,
    hash_bytes,
    preprocess_canvas,
)
from app.services.recognition.base import RecognitionError
from app.services.recognition.factory import get_recognizer
from app.services.storage import build_sample_keys, get_storage

router = APIRouter(tags=["recognition"])
logger = logging.getLogger("brainverse.recognize")


@router.post("/recognize", response_model=RecognizeResponse)
async def recognize(
    payload: RecognizeRequest, db: DbSession = Depends(get_db)
) -> RecognizeResponse:
    settings = get_settings()

    question = db.get(Question, payload.question_id)
    if question is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown question_id")
    session = db.get(SessionModel, payload.session_id)
    if session is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown session_id")
    if len(payload.digits) > settings.MAX_DIGITS_PER_REQUEST:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "too many digits in request")

    digits = sorted(payload.digits, key=lambda d: d.position)

    prepared = []  # (digit_input, raw_bytes, preprocess_result, image_hash)
    blank_positions: list[int] = []
    for digit in digits:
        try:
            raw = decode_base64_image(digit.image)
        except PreprocessError as exc:
            raise HTTPException(422, f"digit {digit.position}: {exc}") from exc
        if len(raw) > settings.MAX_IMAGE_BYTES:
            raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "image too large")
        try:
            result = preprocess_canvas(raw)
        except PreprocessError as exc:
            raise HTTPException(422, f"digit {digit.position}: {exc}") from exc
        if result.is_blank:
            blank_positions.append(digit.position)
        prepared.append((digit, raw, result, hash_bytes(raw)))

    if blank_positions:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "blank_canvas", "positions": blank_positions},
        )

    recognizer = get_recognizer()
    try:
        predictions = await recognizer.predict([item[2].png_bytes for item in prepared])
    except RecognitionError as exc:
        logger.warning("recognition unavailable: %s", exc)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error": "model_unavailable", "detail": str(exc)},
        ) from exc

    storage = get_storage()
    persist = bool(session.consent_status)

    outputs: list[DigitPrediction] = []
    for (digit, raw, result, image_hash), prediction in zip(prepared, predictions):
        sample_id: uuid.UUID | None = None
        stored = False
        if persist:
            sample_id = uuid.uuid4()
            raw_key, proc_key = build_sample_keys(str(session.id), question.id, str(sample_id))
            raw_url = storage.save(raw_key, raw, "image/png")
            proc_url = storage.save(proc_key, result.png_bytes, "image/png")

            # Supersede any previous attempt for this position (e.g. user redrew).
            previous = db.scalars(
                select(DigitSample).where(
                    DigitSample.session_id == session.id,
                    DigitSample.question_id == question.id,
                    DigitSample.digit_position == digit.position,
                    DigitSample.sample_status == SampleStatus.PENDING,
                )
            ).all()
            for row in previous:
                row.sample_status = SampleStatus.REJECTED

            db.add(
                DigitSample(
                    id=sample_id,
                    session_id=session.id,
                    question_id=question.id,
                    digit_position=digit.position,
                    original_image_path=raw_url,
                    processed_image_path=proc_url,
                    image_hash=image_hash,
                    model_prediction=prediction.predicted_digit,
                    model_confidence=prediction.confidence,
                    confirmed_label=None,
                    label_source=LabelSource.UNVERIFIED,
                    model_version=recognizer.model_version,
                    device_type=payload.device_type or session.device_type,
                    input_method=digit.input_method,
                    canvas_width=digit.canvas_width,
                    canvas_height=digit.canvas_height,
                    consent_status=True,
                    sample_status=SampleStatus.PENDING,
                )
            )
            stored = True

        outputs.append(
            DigitPrediction(
                position=digit.position,
                sample_id=sample_id,
                predicted_digit=prediction.predicted_digit,
                confidence=prediction.confidence,
                distribution=prediction.distribution,
                stored=stored,
            )
        )

    if persist:
        db.commit()

    return RecognizeResponse(
        question_id=question.id,
        provider=recognizer.name,
        model_version=recognizer.model_version,
        dev_stub=recognizer.is_dev_stub,
        predictions=outputs,
    )
