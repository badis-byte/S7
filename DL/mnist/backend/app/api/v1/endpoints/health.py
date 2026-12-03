"""System endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.core.config import get_settings

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    dev_stub = settings.MODEL_DEV_STUB or settings.MODEL_PROVIDER.lower() == "stub"
    return {
        "status": "ok",
        "environment": settings.ENVIRONMENT,
        "provider": "stub-dev" if dev_stub else settings.MODEL_PROVIDER,
        "model_configured": bool(settings.MODEL_API_URL) and not dev_stub,
        "model_version": settings.MODEL_VERSION,
        "dev_stub": dev_stub,
    }
