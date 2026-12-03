"""FastAPI application entrypoint."""

from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="Gamified crowdsourced handwritten-digit dataset collection.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)

# Serve locally-stored images (raw + processed) when using the local storage backend.
if settings.STORAGE_BACKEND.lower() == "local":
    os.makedirs(settings.STORAGE_LOCAL_DIR, exist_ok=True)
    app.mount("/media", StaticFiles(directory=settings.STORAGE_LOCAL_DIR), name="media")


@app.get("/", tags=["system"])
def root() -> dict:
    return {"app": settings.APP_NAME, "docs": "/docs", "api": settings.API_V1_PREFIX}
