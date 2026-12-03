"""Selects the active recognizer from configuration."""

from __future__ import annotations

from app.core.config import get_settings
from app.services.recognition.base import BaseRecognizer, RecognitionError
from app.services.recognition.hf_mnist_api import HFMnistApiRecognizer
from app.services.recognition.huggingface import HuggingFaceRecognizer
from app.services.recognition.roboflow import RoboflowRecognizer
from app.services.recognition.stub import StubRecognizer


def get_recognizer() -> BaseRecognizer:
    settings = get_settings()
    provider = (settings.MODEL_PROVIDER or "").strip().lower()

    if settings.MODEL_DEV_STUB or provider == "stub":
        return StubRecognizer()
    if provider in {"hf-mnist-api", "hf_mnist_api", "mnist-api", "mnist_api"}:
        return HFMnistApiRecognizer(settings)
    if provider in {"roboflow", "rf"}:
        return RoboflowRecognizer(settings)
    if provider in {"huggingface", "hf"}:
        return HuggingFaceRecognizer(settings)
    raise RecognitionError(f"unknown MODEL_PROVIDER '{settings.MODEL_PROVIDER}'")
