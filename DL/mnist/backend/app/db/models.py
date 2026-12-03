"""SQLAlchemy ORM models.

Design notes that matter for dataset quality (see spec PART 7 & PART 10):
- A prediction is never a label: ``model_prediction`` and ``confirmed_label`` are
  separate, nullable columns.
- Every drawing canvas becomes exactly one ``DigitSample`` row, so a four-digit
  answer produces four independent, individually labeled samples.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Difficulty(str):
    """Allowed difficulty values (stored as plain strings to keep migrations simple)."""

    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class QuestionType(str):
    SINGLE_DIGIT = "single_digit"
    MULTI_DIGIT = "multi_digit"
    MULTIPLE_CHOICE = "multiple_choice"


class SampleStatus(str):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    FLAGGED = "flagged"
    UNVERIFIED = "unverified"


class LabelSource(str):
    USER_CONFIRMED_MODEL = "user_confirmed_model"
    USER_CORRECTED_MODEL = "user_corrected_model"
    MANUALLY_VERIFIED = "manually_verified"
    UNVERIFIED = "unverified"


DIFFICULTY_POINTS: dict[str, int] = {"easy": 10, "medium": 20, "hard": 30}
NO_HINT_BONUS = 5
COMPLETION_BONUS = 10


class Player(Base):
    """An anonymous, returning participant.

    Created by the browser on first play; its id doubles as an unguessable token
    stored in ``localStorage``. No account or credentials are involved — it only
    groups the sessions a person plays so they can keep going under the same
    nickname and see cumulative stats.
    """

    __tablename__ = "players"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nickname: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    sessions: Mapped[list["Session"]] = relationship(back_populates="player")


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nickname: Mapped[str | None] = mapped_column(String(32), nullable=True)
    player_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("players.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    total_score: Mapped[int] = mapped_column(Integer, default=0)
    total_questions: Mapped[int] = mapped_column(Integer, default=0)
    correct_answers: Mapped[int] = mapped_column(Integer, default=0)
    accuracy: Mapped[float] = mapped_column(Float, default=0.0)
    completion_time: Mapped[float | None] = mapped_column(Float, nullable=True)

    device_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    consent_status: Mapped[bool] = mapped_column(Boolean, default=False)
    leaderboard_eligible: Mapped[bool] = mapped_column(Boolean, default=False)

    player: Mapped["Player | None"] = relationship(back_populates="sessions")

    answers: Mapped[list["AnswerSubmission"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )
    samples: Mapped[list["DigitSample"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)  # e.g. "T01"
    title: Mapped[str] = mapped_column(String(200))
    prompt: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(64), index=True)
    difficulty: Mapped[str] = mapped_column(String(16), index=True)
    question_type: Mapped[str] = mapped_column(String(32))

    correct_answer: Mapped[str] = mapped_column(String(32))
    # JSON-encoded list of accepted answer strings, e.g. '["1989"]'.
    accepted_answers: Mapped[str] = mapped_column(Text, default="[]")
    expected_digit_count: Mapped[int] = mapped_column(Integer)

    explanation: Mapped[str] = mapped_column(Text, default="")
    hint: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    source_reference: Mapped[str | None] = mapped_column(String(512), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0)


class AnswerSubmission(Base):
    __tablename__ = "answer_submissions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), index=True
    )
    question_id: Mapped[str] = mapped_column(
        String(16), ForeignKey("questions.id"), index=True
    )

    recognized_answer: Mapped[str] = mapped_column(String(32))
    confirmed_answer: Mapped[str] = mapped_column(String(32))
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False)
    points_awarded: Mapped[int] = mapped_column(Integer, default=0)
    time_taken: Mapped[float | None] = mapped_column(Float, nullable=True)
    hint_used: Mapped[bool] = mapped_column(Boolean, default=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    session: Mapped[Session] = relationship(back_populates="answers")
    samples: Mapped[list["DigitSample"]] = relationship(
        back_populates="answer_submission", cascade="all, delete-orphan"
    )

    __table_args__ = (
        # A session may submit a given question only once.
        Index("uq_session_question", "session_id", "question_id", unique=True),
    )


class DigitSample(Base):
    __tablename__ = "digit_samples"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), index=True
    )
    question_id: Mapped[str] = mapped_column(
        String(16), ForeignKey("questions.id"), index=True
    )
    answer_submission_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("answer_submissions.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    digit_position: Mapped[int] = mapped_column(Integer)

    original_image_path: Mapped[str] = mapped_column(String(512))
    processed_image_path: Mapped[str] = mapped_column(String(512))
    image_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    model_prediction: Mapped[int | None] = mapped_column(Integer, nullable=True)
    model_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    confirmed_label: Mapped[int | None] = mapped_column(Integer, nullable=True)
    label_source: Mapped[str] = mapped_column(String(32), default=LabelSource.UNVERIFIED)
    model_version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    device_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    input_method: Mapped[str | None] = mapped_column(String(32), nullable=True)
    canvas_width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    canvas_height: Mapped[int | None] = mapped_column(Integer, nullable=True)

    consent_status: Mapped[bool] = mapped_column(Boolean, default=False)
    sample_status: Mapped[str] = mapped_column(
        String(16), default=SampleStatus.PENDING, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    session: Mapped[Session] = relationship(back_populates="samples")
    answer_submission: Mapped[AnswerSubmission | None] = relationship(back_populates="samples")

    __table_args__ = (
        CheckConstraint(
            "confirmed_label IS NULL OR (confirmed_label BETWEEN 0 AND 9)",
            name="ck_confirmed_label_range",
        ),
        CheckConstraint(
            "model_prediction IS NULL OR (model_prediction BETWEEN 0 AND 9)",
            name="ck_model_prediction_range",
        ),
    )


class SampleAudit(Base):
    """Audit trail for administrator actions on a sample (spec PART 12.3).

    Manual corrections never overwrite history: every flag/reject/relabel writes
    a row recording the previous and new values.
    """

    __tablename__ = "sample_audits"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sample_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("digit_samples.id", ondelete="CASCADE"),
        index=True,
    )
    action: Mapped[str] = mapped_column(String(32))  # flag | reject | accept | relabel
    previous_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    new_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    previous_label: Mapped[int | None] = mapped_column(Integer, nullable=True)
    new_label: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class CampaignSetting(Base):
    """Single-row campaign controls (spec PART 12.5)."""

    __tablename__ = "campaign_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    participation_open: Mapped[bool] = mapped_column(Boolean, default=True)
    leaderboard_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    sample_target: Mapped[int | None] = mapped_column(Integer, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )
