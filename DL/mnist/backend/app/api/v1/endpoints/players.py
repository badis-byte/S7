"""Anonymous player identity.

A player is created by the browser on first play and remembered in ``localStorage``.
Its id is the only credential: it lets someone return later, keep their nickname, and
see cumulative stats — without ever signing up. Nothing here is sensitive, so the id
is treated as an unguessable token rather than an authenticated identity.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from app.db.models import Player
from app.db.models import Session as SessionModel
from app.db.session import get_db
from app.schemas import PlayerCreate, PlayerRead, PlayerStatsRead, PlayerUpdate

router = APIRouter(prefix="/players", tags=["players"])


def _get_player_or_404(db: DbSession, player_id: uuid.UUID) -> Player:
    player = db.get(Player, player_id)
    if player is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "unknown player_id")
    return player


@router.post("", response_model=PlayerRead, status_code=status.HTTP_201_CREATED)
def create_player(payload: PlayerCreate, db: DbSession = Depends(get_db)) -> Player:
    nickname = (payload.nickname or "").strip() or None
    player = Player(nickname=nickname)
    db.add(player)
    db.commit()
    db.refresh(player)
    return player


@router.get("/{player_id}", response_model=PlayerStatsRead)
def get_player_stats(player_id: uuid.UUID, db: DbSession = Depends(get_db)) -> PlayerStatsRead:
    """Return a player's profile plus cumulative stats across all of their sessions."""
    player = _get_player_or_404(db, player_id)

    row = db.execute(
        select(
            func.count(SessionModel.id),
            func.count(SessionModel.completed_at),
            func.coalesce(func.sum(SessionModel.total_score), 0),
            func.coalesce(func.sum(SessionModel.correct_answers), 0),
            func.coalesce(func.sum(SessionModel.total_questions), 0),
            func.coalesce(func.max(SessionModel.total_score), 0),
            func.max(SessionModel.started_at),
        ).where(SessionModel.player_id == player.id)
    ).one()

    sessions_played, completed_sessions, total_score, correct, total_questions, best_score, last_played = row
    accuracy = round(correct / total_questions * 100, 2) if total_questions else 0.0

    return PlayerStatsRead(
        player=PlayerRead.model_validate(player),
        sessions_played=sessions_played,
        completed_sessions=completed_sessions,
        total_score=int(total_score),
        correct_answers=int(correct),
        total_questions=int(total_questions),
        accuracy=accuracy,
        best_score=int(best_score),
        last_played_at=last_played,
    )


@router.patch("/{player_id}", response_model=PlayerRead)
def update_player(
    player_id: uuid.UUID,
    payload: PlayerUpdate,
    db: DbSession = Depends(get_db),
) -> Player:
    player = _get_player_or_404(db, player_id)
    if "nickname" in payload.model_fields_set:
        player.nickname = (payload.nickname or "").strip() or None
        db.commit()
        db.refresh(player)
    return player
