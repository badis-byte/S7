"""Scoring and answer-reconstruction tests."""

from __future__ import annotations

import json

from app.db.models import Question
from app.services.scoring import (
    accepted_answers,
    compute_points,
    is_correct_answer,
    reconstruct_answer,
)


def _question(answer: str = "1989", difficulty: str = "easy") -> Question:
    return Question(
        id="E01",
        title="t",
        prompt="p",
        category="explorer",
        difficulty=difficulty,
        question_type="multi_digit",
        correct_answer=answer,
        accepted_answers=json.dumps([answer]),
        expected_digit_count=len(answer),
        explanation="e",
        hint=None,
        image_path=None,
        source_reference=None,
        is_active=True,
        display_order=1,
    )


def test_reconstruct_preserves_order_and_leading_zeros() -> None:
    assert reconstruct_answer({0: 1, 1: 9, 2: 8, 3: 9}) == "1989"
    assert reconstruct_answer({0: 0, 1: 7}) == "07"


def test_exact_matching_only() -> None:
    q = _question("1989")
    assert is_correct_answer(q, "1989")
    assert not is_correct_answer(q, "189")
    assert accepted_answers(q) == ["1989"]


def test_scoring_includes_no_hint_bonus() -> None:
    q = _question("1989", difficulty="hard")
    assert compute_points(q, True, hint_used=False) == 35
    assert compute_points(q, True, hint_used=True) == 30
    assert compute_points(q, False, hint_used=False) == 0
