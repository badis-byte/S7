"""Roboflow hosted-inference provider for digit recognition.

Unlike the other providers this one is an *object detector* (Roboflow 3.0), so it
returns bounding boxes rather than a class distribution. For BRAINVERSE that is
acceptable: the prediction only pre-fills a suggestion the player later confirms or
corrects, so the confirmed label — not the model — is the source of truth.

Contract (verified against ``mnist-classification/1``)::

    POST {MODEL_API_URL}?api_key=<key>&confidence=<pct>
    body  multipart/form-data, field "file" = an image
    ->    {"predictions": [{"class": "7", "confidence": 0.27, "x": .., "y": ..,
                            "width": .., "height": ..}, ...]}

Two operational notes learned from probing the live model:

* It expects **MNIST polarity** (light digit on a dark background) — exactly what our
  preprocessing step produces — and returns nothing for inverted input.
* Its confidences are low, so the threshold must be near the floor
  (``MODEL_MIN_CONFIDENCE``, default 1%). At the API's default (~40%) it detects
  nothing at all on typical handwriting.

The model also emits a spurious ``MNIST`` class alongside ``0``-``9``; those boxes are
ignored. If no digit box is detected, ``RecognitionError`` is raised rather than
fabricating a digit.
"""

from __future__ import annotations

import re

import httpx

from app.core.config import Settings
from app.services.recognition.base import BaseRecognizer, DigitPrediction, RecognitionError

_DIGIT_RE = re.compile(r"(\d)")

_STATUS_MESSAGES: dict[int, str] = {
    400: "recognition API could not read the image",
    401: "recognition API rejected the API key",
    403: "recognition API rejected the API key",
    404: "recognition model was not found",
    413: "image too large for the recognition API",
    429: "recognition API rate limit exceeded, please retry shortly",
}


def _class_to_digit(label: object) -> int | None:
    """Map a detected class to a digit, dropping non-digit classes (e.g. 'MNIST')."""
    match = _DIGIT_RE.search(str(label))
    if match is None:
        return None
    digit = int(match.group(1))
    return digit if 0 <= digit <= 9 else None


class RoboflowRecognizer(BaseRecognizer):
    name = "roboflow"

    def __init__(self, settings: Settings) -> None:
        self._url = (settings.MODEL_API_URL or "").strip()
        self._api_key = settings.MODEL_API_KEY
        self._timeout = settings.MODEL_TIMEOUT
        self._min_confidence = settings.MODEL_MIN_CONFIDENCE
        self.model_version = settings.MODEL_VERSION

    async def predict(self, images: list[bytes]) -> list[DigitPrediction]:
        if not self._url:
            raise RecognitionError("MODEL_API_URL is not configured")
        if not self._api_key:
            raise RecognitionError("MODEL_API_KEY is not configured")

        params = {"api_key": self._api_key, "confidence": str(self._min_confidence)}
        results: list[DigitPrediction] = []
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                for image in images:
                    response = await client.post(
                        self._url,
                        params=params,
                        files={"file": ("digit.png", image, "image/png")},
                    )
                    results.append(self._parse_response(response))
        except httpx.TimeoutException as exc:
            raise RecognitionError("recognition API timed out") from exc
        except httpx.HTTPError as exc:
            raise RecognitionError(f"recognition API unreachable: {exc}") from exc
        return results

    @staticmethod
    def _parse_response(response: httpx.Response) -> DigitPrediction:
        if response.status_code != 200:
            message = _STATUS_MESSAGES.get(
                response.status_code,
                f"recognition API returned HTTP {response.status_code}",
            )
            raise RecognitionError(message)

        try:
            payload = response.json()
        except ValueError as exc:
            raise RecognitionError("recognition API returned a non-JSON response") from exc

        predictions = payload.get("predictions") if isinstance(payload, dict) else None
        distribution = [0.0] * 10
        best_digit: int | None = None
        best_confidence = -1.0

        for entry in predictions or []:
            if not isinstance(entry, dict):
                continue
            digit = _class_to_digit(entry.get("class"))
            if digit is None:
                continue
            try:
                confidence = float(entry.get("confidence", 0.0))
            except (TypeError, ValueError):
                continue
            distribution[digit] = max(distribution[digit], confidence)
            if confidence > best_confidence:
                best_confidence = confidence
                best_digit = digit

        if best_digit is None:
            raise RecognitionError("recognition model detected no digit")

        has_distribution = any(score > 0 for score in distribution)
        return DigitPrediction(
            predicted_digit=best_digit,
            confidence=best_confidence,
            distribution=distribution if has_distribution else None,
        )
