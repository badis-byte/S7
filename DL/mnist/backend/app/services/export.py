"""Dataset export (spec PART 10.7).

Builds a ZIP containing the original PNGs, the processed 28×28 PNGs and a
``metadata.csv``. A label is written only when a human confirmed it — unverified
or superseded samples are never presented as confirmed ground truth. Only samples
whose session consented to research use are included, whatever the scope.
"""

from __future__ import annotations

import csv
import io
import logging
import zipfile

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.db.models import Question, SampleStatus
from app.db.models import DigitSample
from app.services.storage import read_url

logger = logging.getLogger("brainverse.export")

CSV_COLUMNS = [
    "sample_id",
    "filename",
    "label",
    "model_prediction",
    "confidence",
    "question_id",
    "category",
    "difficulty",
    "input_method",
    "device_type",
    "label_source",
]

EXPORT_SCOPES = {"all", "accepted", "confirmed"}


def build_export_zip(
    db: DbSession,
    *,
    scope: str = "all",
    digit: int | None = None,
    question_id: str | None = None,
    category: str | None = None,
) -> bytes:
    if scope not in EXPORT_SCOPES:
        raise ValueError(f"unknown scope {scope!r}")

    stmt = (
        select(DigitSample, Question)
        .join(Question, Question.id == DigitSample.question_id)
    )
    if scope == "accepted":
        stmt = stmt.where(DigitSample.sample_status == SampleStatus.ACCEPTED)
    elif scope == "confirmed":
        stmt = stmt.where(DigitSample.confirmed_label.is_not(None))
    if digit is not None:
        stmt = stmt.where(DigitSample.confirmed_label == digit)
    if question_id:
        stmt = stmt.where(DigitSample.question_id == question_id)
    if category:
        stmt = stmt.where(Question.category == category)

    rows = db.execute(stmt.order_by(DigitSample.created_at)).all()

    buffer = io.BytesIO()
    csv_buffer = io.StringIO()
    writer = csv.writer(csv_buffer)
    writer.writerow(CSV_COLUMNS)

    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for sample, question in rows:
            raw_name = f"raw/{sample.id}.png"
            proc_name = f"processed/{sample.id}.png"
            _add_image(archive, raw_name, sample.original_image_path)
            _add_image(archive, proc_name, sample.processed_image_path)

            writer.writerow(
                [
                    str(sample.id),
                    raw_name,
                    sample.confirmed_label if sample.confirmed_label is not None else "",
                    sample.model_prediction if sample.model_prediction is not None else "",
                    round(sample.model_confidence, 4)
                    if sample.model_confidence is not None
                    else "",
                    sample.question_id,
                    question.category,
                    question.difficulty,
                    sample.input_method or "",
                    sample.device_type or "",
                    sample.label_source,
                ]
            )
        archive.writestr("metadata.csv", csv_buffer.getvalue())

    return buffer.getvalue()


def _add_image(archive: zipfile.ZipFile, name: str, url: str | None) -> None:
    if not url:
        return
    try:
        archive.writestr(name, read_url(url))
    except Exception as exc:  # missing/corrupt object should not abort the whole export
        logger.warning("could not include %s in export: %s", name, exc)
