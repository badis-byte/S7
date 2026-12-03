"""Application configuration, loaded from environment variables.

Nothing here is hardcoded in the application logic: model endpoints, credentials,
storage and database access all flow through this single settings object.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    # ---- Application ----
    APP_NAME: str = "BRAINVERSE"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: str = "http://localhost:3000"

    # ---- Database ----
    DATABASE_URL: str = (
        "postgresql+psycopg2://brainverse:brainverse@localhost:5432/brainverse"
    )

    # ---- Object storage ----
    STORAGE_BACKEND: str = "local"  # local | s3
    STORAGE_LOCAL_DIR: str = "storage_data"
    STORAGE_PUBLIC_BASE_URL: str = "http://localhost:8000/media"
    S3_ENDPOINT_URL: str | None = None
    S3_BUCKET: str | None = None
    S3_ACCESS_KEY: str | None = None
    S3_SECRET_KEY: str | None = None
    S3_REGION: str | None = None

    # ---- Recognition model ----
    # hf-mnist-api -> self-hosted REST API (HF Space): POST {MODEL_API_URL}/api/v1/predict
    # roboflow     -> Roboflow hosted inference (object detector): POST {MODEL_API_URL}
    # huggingface  -> HF Inference API: raw PNG body to MODEL_API_URL
    # stub         -> deterministic dev stub (never enable in production)
    MODEL_PROVIDER: str = "hf-mnist-api"  # hf-mnist-api | roboflow | huggingface | stub
    MODEL_API_URL: str = ""
    MODEL_API_KEY: str | None = None
    MODEL_TIMEOUT: float = 10.0
    MODEL_VERSION: str = "unset"
    MODEL_INPUT_FORMAT: str = "28x28_grayscale_png"
    # Detection threshold (percent) for detector-style providers such as Roboflow.
    # Their scores on handwriting are low, so this must stay near the floor.
    MODEL_MIN_CONFIDENCE: float = 1.0
    MODEL_DEV_STUB: bool = False

    # ---- Safety limits ----
    MAX_IMAGE_BYTES: int = 1_000_000
    MAX_DIGITS_PER_REQUEST: int = 8

    # ---- Campaign controls ----
    LEADERBOARD_ENABLED: bool = True
    ADMIN_API_TOKEN: str | None = None

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
