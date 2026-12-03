"""Create tables and seed the question bank.

Usage:
    python -m app.seed

This is a development convenience that also runs content validation. For real
deployments use Alembic migrations (``alembic upgrade head``).
"""

from __future__ import annotations

import json
import logging

from app.content import CATEGORIES, CATEGORY_BY_SLUG
from app.db import models  # noqa: F401  (ensure models are registered)
from app.db.base import Base
from app.db.models import Question
from app.db.session import SessionLocal, engine
from app.question_assets import DIAGRAMS
from app.seed_questions import QUESTIONS
from app.services.storage import get_storage

logger = logging.getLogger("brainverse.seed")


def validate_questions() -> None:
    """Fail fast if any seed question is malformed (spec PART 3.5)."""
    seen: set[str] = set()
    for item in QUESTIONS:
        qid = item["id"]
        assert qid not in seen, f"duplicate question id {qid}"
        seen.add(qid)

        assert item["category"] in CATEGORY_BY_SLUG, f"{qid}: unknown category {item['category']}"
        assert item["correct_answer"].isdigit(), f"{qid}: answer must be a non-negative integer"

        expected = item["expected_digit_count"]
        assert expected == len(item["correct_answer"]), (
            f"{qid}: expected_digit_count={expected} does not match answer "
            f"'{item['correct_answer']}'"
        )
        assert item.get("explanation"), f"{qid}: missing explanation"
        # The Observer category must ship an actual visual diagram (spec PART 3.4).
        if item["category"] == "observer":
            assert qid in DIAGRAMS, f"{qid}: Observer questions require a visual diagram"


def publish_diagrams() -> dict[str, str]:
    """Upload the Observer diagrams to storage; return {question_id: url}."""
    storage = get_storage()
    return {
        qid: storage.save(f"questions/{filename}", svg.encode("utf-8"), "image/svg+xml")
        for qid, (filename, svg) in DIAGRAMS.items()
    }


def create_tables() -> None:
    Base.metadata.create_all(bind=engine)


def seed_questions() -> tuple[int, int]:
    created = updated = 0
    diagram_urls = publish_diagrams()
    with SessionLocal() as db:
        for order, item in enumerate(QUESTIONS, start=1):
            expected = item["expected_digit_count"]
            qtype = "single_digit" if expected == 1 else "multi_digit"
            fields = {
                "title": item["title"],
                "prompt": item["prompt"],
                "category": item["category"],
                "difficulty": item["difficulty"],
                "question_type": qtype,
                "correct_answer": item["correct_answer"],
                "accepted_answers": json.dumps([item["correct_answer"]]),
                "expected_digit_count": expected,
                "explanation": item.get("explanation", ""),
                "hint": item.get("hint"),
                "image_path": diagram_urls.get(item["id"]) or item.get("image_path"),
                "source_reference": item.get("source_reference"),
                "is_active": True,
                "display_order": order,
            }
            row = db.get(Question, item["id"])
            if row is None:
                db.add(Question(id=item["id"], **fields))
                created += 1
            else:
                for key, value in fields.items():
                    setattr(row, key, value)
                updated += 1
        db.commit()
    return created, updated


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    validate_questions()
    create_tables()
    created, updated = seed_questions()
    print(
        f"OK — {len(CATEGORIES)} categories, {created} created / {updated} updated "
        f"of {len(QUESTIONS)} questions."
    )


if __name__ == "__main__":
    main()
