"""Recognition provider interface.

The frontend is never coupled to a specific model. Everything goes through
``BaseRecognizer``; swapping Hugging Face for a self-hosted model is a config change.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


class RecognitionError(RuntimeError):
    """Raised when the classifier is unavailable or returns an invalid response.

    The API layer maps this to HTTP 503 ``model_unavailable``. A prediction is
    never fabricated to hide a failure.
    """


@dataclass
class DigitPrediction:
    predicted_digit: int
    confidence: float
    distribution: list[float] | None = None


class BaseRecognizer(ABC):
    """A batch digit classifier operating on 28x28 MNIST-polarity PNG images."""

    name: str = "base"
    model_version: str = "unset"
    is_dev_stub: bool = False

    @abstractmethod
    async def predict(self, images: list[bytes]) -> list[DigitPrediction]:
        """Classify a batch of PNG images, preserving input order."""
