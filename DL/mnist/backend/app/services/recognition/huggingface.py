"""Hugging Face Inference API provider for digit classification.

Each 28x28 MNIST-polarity PNG is POSTed as the raw request body to ``MODEL_API_URL``
(the full ``.../models/<owner>/<model>`` endpoint). HF returns a ranked list of
``{"label": ..., "score": ...}`` entries; we parse the digit from each label.

If the endpoint is missing, unreachable or warming up, ``RecognitionError`` is raised
so the API can respond with a friendly 503 — never a fabricated prediction.
"""

from __future__ import annotations

import re

import httpx

from app.core.config import Settings
from app.services.recognition.base import BaseRecognizer, DigitPrediction, RecognitionError

_WORD_TO_DIGIT = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4,
    "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
}
_DIGIT_RE = re.compile(r"(\d)")


def _label_to_digit(label: str) -> int | None:
    text = str(label).strip().lower()
    if text.isdigit() and 0 <= int(text) <= 9:
        return int(text)
    if text in _WORD_TO_DIGIT:
        return _WORD_TO_DIGIT[text]
    match = _DIGIT_RE.search(text)
    if match:
        return int(match.group(1))
    return None


class HuggingFaceRecognizer(BaseRecognizer):
    name = "huggingface"

    def __init__(self, settings: Settings) -> None:
        self._url = (settings.MODEL_API_URL or "").strip()
        self._api_key = settings.MODEL_API_KEY
        self._timeout = settings.MODEL_TIMEOUT
        self.model_version = settings.MODEL_VERSION

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "image/png", "Accept": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    async def predict(self, images: list[bytes]) -> list[DigitPrediction]:
        if not self._url:
            raise RecognitionError("MODEL_API_URL is not configured")

        results: list[DigitPrediction] = []
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                for image in images:
                    response = await client.post(self._url, headers=self._headers(), content=image)
                    results.append(self._parse_response(response))
        except httpx.TimeoutException as exc:
            raise RecognitionError("recognition model timed out") from exc
        except httpx.HTTPError as exc:
            raise RecognitionError(f"recognition model unreachable: {exc}") from exc
        return results

    @staticmethod
    def _parse_response(response: httpx.Response) -> DigitPrediction:
        if response.status_code == 503:
            raise RecognitionError("recognition model is warming up, please retry")
        if response.status_code != 200:
            raise RecognitionError(
                f"recognition model returned HTTP {response.status_code}"
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise RecognitionError("recognition model returned a non-JSON response") from exc

        if isinstance(payload, dict) and payload.get("error"):
            raise RecognitionError(str(payload["error"]))

        entries = payload if isinstance(payload, list) else [payload]
        distribution = [0.0] * 10
        best_digit: int | None = None
        best_score = -1.0

        for entry in entries:
            if not isinstance(entry, dict):
                continue
            digit = _label_to_digit(entry.get("label", ""))
            score = float(entry.get("score", 0.0))
            if digit is None:
                continue
            distribution[digit] = max(distribution[digit], score)
            if score > best_score:
                best_score = score
                best_digit = digit

        if best_digit is None:
            raise RecognitionError("could not parse a digit from the model response")

        has_distribution = any(score > 0 for score in distribution)
        return DigitPrediction(
            predicted_digit=best_digit,
            confidence=best_score,
            distribution=distribution if has_distribution else None,
        )
