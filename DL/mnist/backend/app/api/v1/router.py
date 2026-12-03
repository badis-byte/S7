"""Aggregates all v1 endpoint routers."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    answers,
    health,
    leaderboard,
    players,
    questions,
    recognize,
    sessions,
    stats,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(players.router)
api_router.include_router(sessions.router)
api_router.include_router(questions.router)
api_router.include_router(recognize.router)
api_router.include_router(answers.router)
api_router.include_router(stats.router)
api_router.include_router(leaderboard.router)
api_router.include_router(admin.router)
