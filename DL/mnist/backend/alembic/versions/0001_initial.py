"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-03
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "questions",
        sa.Column("id", sa.String(length=16), primary_key=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("difficulty", sa.String(length=16), nullable=False),
        sa.Column("question_type", sa.String(length=32), nullable=False),
        sa.Column("correct_answer", sa.String(length=32), nullable=False),
        sa.Column("accepted_answers", sa.Text(), nullable=False),
        sa.Column("expected_digit_count", sa.Integer(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("hint", sa.Text(), nullable=True),
        sa.Column("image_path", sa.String(length=512), nullable=True),
        sa.Column("source_reference", sa.String(length=512), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False),
    )
    op.create_index("ix_questions_category", "questions", ["category"])
    op.create_index("ix_questions_difficulty", "questions", ["difficulty"])
    op.create_index("ix_questions_is_active", "questions", ["is_active"])

    op.create_table(
        "sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("nickname", sa.String(length=32), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("total_score", sa.Integer(), nullable=False),
        sa.Column("total_questions", sa.Integer(), nullable=False),
        sa.Column("correct_answers", sa.Integer(), nullable=False),
        sa.Column("accuracy", sa.Float(), nullable=False),
        sa.Column("completion_time", sa.Float(), nullable=True),
        sa.Column("device_type", sa.String(length=32), nullable=True),
        sa.Column("consent_status", sa.Boolean(), nullable=False),
        sa.Column("leaderboard_eligible", sa.Boolean(), nullable=False),
    )

    op.create_table(
        "answer_submissions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.String(length=16), nullable=False),
        sa.Column("recognized_answer", sa.String(length=32), nullable=False),
        sa.Column("confirmed_answer", sa.String(length=32), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("points_awarded", sa.Integer(), nullable=False),
        sa.Column("time_taken", sa.Float(), nullable=True),
        sa.Column("hint_used", sa.Boolean(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"]),
    )
    op.create_index("ix_answer_submissions_session_id", "answer_submissions", ["session_id"])
    op.create_index("ix_answer_submissions_question_id", "answer_submissions", ["question_id"])
    op.create_index(
        "uq_session_question",
        "answer_submissions",
        ["session_id", "question_id"],
        unique=True,
    )

    op.create_table(
        "digit_samples",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("question_id", sa.String(length=16), nullable=False),
        sa.Column("answer_submission_id", sa.Uuid(), nullable=True),
        sa.Column("digit_position", sa.Integer(), nullable=False),
        sa.Column("original_image_path", sa.String(length=512), nullable=False),
        sa.Column("processed_image_path", sa.String(length=512), nullable=False),
        sa.Column("image_hash", sa.String(length=64), nullable=True),
        sa.Column("model_prediction", sa.Integer(), nullable=True),
        sa.Column("model_confidence", sa.Float(), nullable=True),
        sa.Column("confirmed_label", sa.Integer(), nullable=True),
        sa.Column("label_source", sa.String(length=32), nullable=False),
        sa.Column("model_version", sa.String(length=64), nullable=True),
        sa.Column("device_type", sa.String(length=32), nullable=True),
        sa.Column("input_method", sa.String(length=32), nullable=True),
        sa.Column("canvas_width", sa.Integer(), nullable=True),
        sa.Column("canvas_height", sa.Integer(), nullable=True),
        sa.Column("consent_status", sa.Boolean(), nullable=False),
        sa.Column("sample_status", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"]),
        sa.ForeignKeyConstraint(
            ["answer_submission_id"], ["answer_submissions.id"], ondelete="CASCADE"
        ),
        sa.CheckConstraint(
            "confirmed_label IS NULL OR (confirmed_label BETWEEN 0 AND 9)",
            name="ck_confirmed_label_range",
        ),
        sa.CheckConstraint(
            "model_prediction IS NULL OR (model_prediction BETWEEN 0 AND 9)",
            name="ck_model_prediction_range",
        ),
    )
    op.create_index("ix_digit_samples_session_id", "digit_samples", ["session_id"])
    op.create_index("ix_digit_samples_question_id", "digit_samples", ["question_id"])
    op.create_index("ix_digit_samples_answer_submission_id", "digit_samples", ["answer_submission_id"])
    op.create_index("ix_digit_samples_image_hash", "digit_samples", ["image_hash"])
    op.create_index("ix_digit_samples_sample_status", "digit_samples", ["sample_status"])


def downgrade() -> None:
    op.drop_table("digit_samples")
    op.drop_table("answer_submissions")
    op.drop_table("sessions")
    op.drop_table("questions")
