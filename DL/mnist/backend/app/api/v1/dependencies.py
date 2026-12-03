"""Shared FastAPI dependencies."""

from __future__ import annotations

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def require_admin(x_admin_token: str | None = Header(default=None)) -> None:
    """Gate every admin endpoint behind a shared token (spec PART 12).

    Fails closed: if no token is configured the admin API is disabled entirely,
    so a misconfigured deployment can never expose the dataset anonymously.
    """
    settings = get_settings()
    if not settings.ADMIN_API_TOKEN:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "admin API is disabled (set ADMIN_API_TOKEN to enable it)",
        )
    if x_admin_token != settings.ADMIN_API_TOKEN:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid admin token")
