"""Object storage abstraction for raw and processed digit images.

Two backends ship by default and are selected with ``STORAGE_BACKEND``:
- ``local``: filesystem under ``STORAGE_LOCAL_DIR`` (served by the app at /media).
- ``s3``: any S3-compatible provider (Supabase Storage, Cloudflare R2, MinIO, AWS).

Large base64 payloads are never stored in PostgreSQL; only the resulting paths/URLs are.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from pathlib import Path

from app.core.config import get_settings


class Storage(ABC):
    @abstractmethod
    def save(self, key: str, data: bytes, content_type: str = "image/png") -> str:
        """Persist ``data`` under ``key`` and return a public URL/path."""

    @abstractmethod
    def url_for(self, key: str) -> str:
        """Return the public URL for an already-stored key."""

    @abstractmethod
    def read(self, key: str) -> bytes:
        """Return the stored bytes for ``key`` (used by the dataset export)."""


class LocalStorage(Storage):
    def __init__(self, base_dir: str, public_base_url: str) -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.public_base_url = public_base_url.rstrip("/")

    def _path(self, key: str) -> Path:
        safe = key.replace("\\", "/").lstrip("/")
        # Guard against path traversal outside the storage root.
        path = (self.base_dir / safe).resolve()
        if not str(path).startswith(str(self.base_dir.resolve())):
            raise ValueError("invalid storage key")
        return path

    def save(self, key: str, data: bytes, content_type: str = "image/png") -> str:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return self.url_for(key)

    def url_for(self, key: str) -> str:
        return f"{self.public_base_url}/{key.replace(chr(92), '/').lstrip('/')}"

    def read(self, key: str) -> bytes:
        return self._path(key).read_bytes()


class S3Storage(Storage):
    def __init__(self) -> None:
        settings = get_settings()
        import boto3  # imported lazily so local dev does not require boto3

        if not settings.S3_BUCKET:
            raise RuntimeError("S3_BUCKET must be configured when STORAGE_BACKEND=s3")
        self.bucket = settings.S3_BUCKET
        self.base_url = (settings.STORAGE_PUBLIC_BASE_URL or "").rstrip("/")
        session = boto3.session.Session(
            aws_access_key_id=settings.S3_ACCESS_KEY,
            aws_secret_access_key=settings.S3_SECRET_KEY,
            region_name=settings.S3_REGION,
        )
        self.client = session.client("s3", endpoint_url=settings.S3_ENDPOINT_URL or None)

    def save(self, key: str, data: bytes, content_type: str = "image/png") -> str:
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)
        return self.url_for(key)

    def url_for(self, key: str) -> str:
        if self.base_url:
            return f"{self.base_url}/{key.lstrip('/')}"
        return f"s3://{self.bucket}/{key.lstrip('/')}"

    def read(self, key: str) -> bytes:
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        return response["Body"].read()


_storage: Storage | None = None


def get_storage() -> Storage:
    global _storage
    if _storage is None:
        settings = get_settings()
        if settings.STORAGE_BACKEND.lower() == "s3":
            _storage = S3Storage()
        else:
            _storage = LocalStorage(
                base_dir=os.path.abspath(settings.STORAGE_LOCAL_DIR),
                public_base_url=settings.STORAGE_PUBLIC_BASE_URL,
            )
    return _storage


def build_sample_keys(session_id: str, question_id: str, sample_id: str) -> tuple[str, str]:
    """Return (raw_key, processed_key) for a single digit sample."""
    prefix = f"sessions/{session_id}/{question_id}/{sample_id}"
    return f"{prefix}_raw.png", f"{prefix}_proc28.png"


def key_from_url(url: str) -> str:
    """Recover the storage key from a URL previously returned by :func:`Storage.save`."""
    settings = get_settings()
    base = (settings.STORAGE_PUBLIC_BASE_URL or "").rstrip("/")
    if base and url.startswith(base + "/"):
        return url[len(base) + 1 :]
    if url.startswith("s3://"):
        parts = url[5:].split("/", 1)
        return parts[1] if len(parts) == 2 else ""
    return url.replace("\\", "/").lstrip("/")


def read_url(url: str) -> bytes:
    """Read the stored bytes for a URL/path recorded on a sample."""
    return get_storage().read(key_from_url(url))
