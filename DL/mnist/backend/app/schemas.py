"""Pydantic request/response schemas.

Public question schemas deliberately omit ``correct_answer`` / ``explanation`` so the
answer key is never exposed on public endpoints.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

# --------------------------------------------------------------------------- players


class PlayerCreate(BaseModel):
    nickname: str | None = Field(default=None, max_length=32)


class PlayerUpdate(BaseModel):
    nickname: str | None = Field(default=None, max_length=32)


class PlayerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nickname: str | None
    created_at: datetime
    last_seen_at: datetime


class PlayerStatsRead(BaseModel):
    """A returning player's profile plus cumulative stats across all their sessions."""

    player: PlayerRead
    sessions_played: int
    completed_sessions: int
    total_score: int
    correct_answers: int
    total_questions: int
    accuracy: float
    best_score: int
    last_played_at: datetime | None


# --------------------------------------------------------------------------- sessions


class SessionCreate(BaseModel):
    nickname: str | None = Field(default=None, max_length=32)
    device_type: str | None = Field(default=None, max_length=32)
    consent_status: bool = False
    player_id: uuid.UUID | None = None


class SessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nickname: str | None
    started_at: datetime
    completed_at: datetime | None
    total_score: int
    total_questions: int
    correct_answers: int
    accuracy: float
    completion_time: float | None
    device_type: str | None
    consent_status: bool
    leaderboard_eligible: bool


class SessionCompleteRequest(BaseModel):
    completion_time: float | None = Field(default=None, ge=0)
    leaderboard_eligible: bool = False


# --------------------------------------------------------------------------- questions


class CategoryRead(BaseModel):
    name: str
    slug: str
    description: str
    question_count: int
    difficulty_range: str
    icon: str


class QuestionPublic(BaseModel):
    """A question as seen during a challenge. Never includes the answer key."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    prompt: str
    category: str
    difficulty: str
    question_type: str
    expected_digit_count: int
    hint: str | None
    image_path: str | None
    display_order: int


class QuestionSetRead(BaseModel):
    category: str | None
    difficulty: str | None
    mode: str
    questions: list[QuestionPublic]


# --------------------------------------------------------------------------- recognition


class DigitInput(BaseModel):
    position: int = Field(ge=0, le=63)
    image: str = Field(description="Base64-encoded PNG of a single 280x280 digit canvas.")
    canvas_width: int | None = Field(default=None, ge=1)
    canvas_height: int | None = Field(default=None, ge=1)
    input_method: str | None = Field(default=None, max_length=32)  # mouse | touch | stylus


class RecognizeRequest(BaseModel):
    session_id: uuid.UUID
    question_id: str = Field(max_length=16)
    device_type: str | None = Field(default=None, max_length=32)
    digits: list[DigitInput] = Field(min_length=1)


class DigitPrediction(BaseModel):
    position: int
    sample_id: uuid.UUID | None = None
    predicted_digit: int
    confidence: float
    distribution: list[float] | None = None
    stored: bool = Field(description="Whether the sample was persisted to storage.")


class RecognizeResponse(BaseModel):
    question_id: str
    provider: str
    model_version: str
    dev_stub: bool = Field(
        default=False,
        description="True when predictions come from the development stub, not a real model.",
    )
    predictions: list[DigitPrediction]


# --------------------------------------------------------------------------- answers


class ConfirmedDigit(BaseModel):
    # Every drawing is stored, so ``sample_id`` is normally present. It stays
    # optional so an answer can still be scored if a sample is missing — the
    # user-confirmed label is the source of truth for the answer, never the
    # model prediction.
    sample_id: uuid.UUID | None = None
    position: int = Field(ge=0, le=63)
    confirmed_label: int = Field(ge=0, le=9)


class AnswerSubmitRequest(BaseModel):
    session_id: uuid.UUID
    question_id: str = Field(max_length=16)
    digits: list[ConfirmedDigit] = Field(min_length=1)
    time_taken: float | None = Field(default=None, ge=0)
    hint_used: bool = False


class AnswerResult(BaseModel):
    question_id: str
    recognized_answer: str
    confirmed_answer: str
    is_correct: bool
    points_awarded: int
    correct_answer: str
    accepted_answers: list[str]
    explanation: str
    session_total_score: int
    session_correct_answers: int
    session_total_questions: int
    accuracy: float


# --------------------------------------------------------------------------- results


class QuestionResultRead(BaseModel):
    """One answered question, as shown on the shareable results page.

    The answer key is safe to include here because the question has already been
    answered and scored in this session.
    """

    question_id: str
    title: str
    category: str
    difficulty: str
    confirmed_answer: str
    is_correct: bool
    points_awarded: int
    correct_answer: str
    explanation: str
    hint_used: bool


class SessionResultsRead(BaseModel):
    session: SessionRead
    nickname: str | None
    rank: int | None = None
    results: list[QuestionResultRead]


# --------------------------------------------------------------------------- leaderboard


class LeaderboardEntry(BaseModel):
    """A single public leaderboard row, one per participant.

    Pseudonymous: only nickname + score data. ``entry_id`` identifies the ranked
    participant (their ``player_id``, or a session id for anonymous rounds).
    """

    rank: int
    entry_id: uuid.UUID
    nickname: str | None
    total_score: int
    correct_answers: int
    total_questions: int
    completion_time: float | None
    accuracy: float


class LeaderboardRead(BaseModel):
    leaderboard_enabled: bool
    entries: list[LeaderboardEntry]


# --------------------------------------------------------------------------- admin


class SampleRead(BaseModel):
    """An administrator's view of one digit sample — includes both stored images.

    Built explicitly (not ``from_attributes``) because the API exposes the model's
    ``*_path`` columns as public ``*_url`` fields.
    """

    id: uuid.UUID
    session_id: uuid.UUID
    question_id: str
    digit_position: int
    original_image_url: str
    processed_image_url: str
    model_prediction: int | None
    model_confidence: float | None
    confirmed_label: int | None
    label_source: str
    model_version: str | None
    device_type: str | None
    input_method: str | None
    canvas_width: int | None
    canvas_height: int | None
    sample_status: str
    consent_status: bool
    created_at: datetime


class SampleListRead(BaseModel):
    total: int
    items: list[SampleRead]


class SampleUpdateRequest(BaseModel):
    sample_status: str | None = Field(default=None, pattern="^(pending|accepted|rejected|flagged|unverified)$")
    confirmed_label: int | None = Field(default=None, ge=0, le=9)
    note: str | None = Field(default=None, max_length=500)


class QuestionAdmin(BaseModel):
    """Full question including the answer key — admin only."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    prompt: str
    category: str
    difficulty: str
    question_type: str
    correct_answer: str
    accepted_answers: str
    expected_digit_count: int
    explanation: str
    hint: str | None
    image_path: str | None
    source_reference: str | None
    is_active: bool
    display_order: int


class QuestionUpsert(BaseModel):
    id: str | None = Field(default=None, max_length=16)
    title: str = Field(max_length=200)
    prompt: str
    category: str = Field(max_length=64)
    difficulty: str = Field(pattern="^(easy|medium|hard)$")
    correct_answer: str = Field(max_length=32)
    accepted_answers: list[str] = Field(default_factory=list)
    expected_digit_count: int = Field(ge=1, le=16)
    explanation: str = ""
    hint: str | None = None
    image_path: str | None = Field(default=None, max_length=512)
    source_reference: str | None = Field(default=None, max_length=512)
    is_active: bool = True
    display_order: int = 0


class CampaignSettingsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    participation_open: bool
    leaderboard_enabled: bool
    sample_target: int | None


class CampaignSettingsUpdate(BaseModel):
    participation_open: bool | None = None
    leaderboard_enabled: bool | None = None
    sample_target: int | None = Field(default=None, ge=0)


class QuestionCount(BaseModel):
    question_id: str
    title: str
    count: int


class DailyCount(BaseModel):
    date: str
    count: int


class DashboardRead(BaseModel):
    total_participants: int
    completed_sessions: int
    total_questions_answered: int
    total_samples: int
    confirmed_samples: int
    unverified_samples: int
    rejected_samples: int
    average_score: float
    completion_rate: float
    samples_per_digit: dict[str, int]
    samples_per_category: dict[str, int]
    samples_per_question: list[QuestionCount]
    device_distribution: dict[str, int]
    input_method_distribution: dict[str, int]
    daily_participation: list[DailyCount]
    recognition_accuracy: float | None
    model_provider: str
    model_version: str
    model_dev_stub: bool
