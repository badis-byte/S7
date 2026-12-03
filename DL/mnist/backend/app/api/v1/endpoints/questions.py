"""Question and category endpoints. The answer key is never exposed publicly."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from app.content import CATEGORIES, CATEGORY_BY_SLUG, difficulty_range
from app.db.models import Question
from app.db.session import get_db
from app.schemas import CategoryRead, QuestionPublic, QuestionSetRead
from app.services.campaign import get_campaign_settings

router = APIRouter(prefix="/questions", tags=["questions"])


@router.get("/categories", response_model=list[CategoryRead])
def list_categories(db: DbSession = Depends(get_db)) -> list[CategoryRead]:
    result: list[CategoryRead] = []
    for category in CATEGORIES:
        slug = category["slug"]
        rows = db.scalars(
            select(Question).where(Question.category == slug, Question.is_active.is_(True))
        ).all()
        result.append(
            CategoryRead(
                name=category["name"],
                slug=slug,
                description=category["description"],
                question_count=len(rows),
                difficulty_range=difficulty_range({q.difficulty for q in rows}),
                icon=category["icon"],
            )
        )
    return result


@router.get("/random", response_model=QuestionSetRead)
def random_questions(
    category: str | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    mode: str = Query(default="mixed"),
    limit: int = Query(default=10, ge=1, le=20),
    db: DbSession = Depends(get_db),
) -> QuestionSetRead:
    if category is not None and category not in CATEGORY_BY_SLUG:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "unknown category")
    if not get_campaign_settings(db).participation_open:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "participation is currently closed")

    stmt = select(Question).where(Question.is_active.is_(True))
    if category:
        stmt = stmt.where(Question.category == category)
    if difficulty:
        stmt = stmt.where(Question.difficulty == difficulty)

    questions = db.scalars(stmt.order_by(func.random()).limit(limit)).all()
    return QuestionSetRead(
        category=category,
        difficulty=difficulty,
        mode=mode,
        questions=[QuestionPublic.model_validate(q) for q in questions],
    )


@router.get("/{question_id}", response_model=QuestionPublic)
def get_question(question_id: str, db: DbSession = Depends(get_db)) -> QuestionPublic:
    question = db.get(Question, question_id)
    if question is None or not question.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown question_id")
    return QuestionPublic.model_validate(question)
