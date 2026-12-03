"""Answer reconstruction, evaluation and scoring — all server-side.

Two independent processes (spec PART 7.3):
- Recognition: what digit did the user write?
- Evaluation: is the reconstructed number the correct answer?

Scoring never depends on model confidence, and the frontend never supplies a score.
"""

from __future__ import annotations

import json

from app.db.models import (
    COMPLETION_BONUS,
    DIFFICULTY_POINTS,
    NO_HINT_BONUS,
    Question,
)


def reconstruct_answer(labels_by_position: dict[int, int]) -> str:
    """Concatenate confirmed digit labels in position order (string, not float)."""
    if not labels_by_position:
        return ""
    return "".join(str(labels_by_position[pos]) for pos in sorted(labels_by_position))


def accepted_answers(question: Question) -> list[str]:
    values: list[str] = [question.correct_answer]
    try:
        parsed = json.loads(question.accepted_answers or "[]")
    except json.JSONDecodeError:
        parsed = []
    for value in parsed:
        text = str(value)
        if text not in values:
            values.append(text)
    return values


def is_correct_answer(question: Question, reconstructed: str) -> bool:
    return reconstructed.strip() in {a.strip() for a in accepted_answers(question)}


def compute_points(question: Question, correct: bool, hint_used: bool) -> int:
    if not correct:
        return 0
    points = DIFFICULTY_POINTS.get(question.difficulty, 0)
    if not hint_used:
        points += NO_HINT_BONUS
    return points


def completion_bonus() -> int:
    return COMPLETION_BONUS
