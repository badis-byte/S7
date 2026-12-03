"""Self-hosted MNIST REST API provider.

Targets the FastAPI "MNIST Digit Recognition API" (EfficientNetV2S via timm) that is
deployed as a Hugging Face Space with the Docker SDK. Its contract differs from the
Inference API one:

    POST {base}/api/v1/predict
    header  X-API-Key: <key>
    body    multipart/form-data, field "file" = an image

and it answers with:

    {"prediction": "7", "confidence": 0.998712,
     "probabilities": {"0": ..., ..., "9": ...},
     "top3": [{"label": "7", "confidence": ...}, ...]}

We send the 28x28 MNIST-polarity PNG produced by our preprocessing step: the service
does its own Resize(32, 32) + MNIST normalization, so our processed image matches the
distribution it was trained on (light digit on a black background).

``MODEL_API_URL`` is the Space base URL (``https://<space>.hf.space``); the
``/api/v1/predict`` path is appended automatically when it is not already present.

Every failure — missing config, HTTP error, timeout, unparseable payload — raises
``RecognitionError`` so the API answers with a 503 and a prediction is never fabricated.
"""

from __future__ import annotations

import re

import httpx

from app.core.config import Settings
from app.services.recognition.base import BaseRecognizer, DigitPrediction, RecognitionError

_DIGIT_RE = re.compile(r"(\d)")

_STATUS_MESSAGES: dict[int, str] = {
    401: "recognition API rejected the request (missing API key)",
    403: "recognition API rejected the API key",
    413: "image too large for the recognition API",
    415: "image format not supported by the recognition API",
    422: "recognition API could not read the image",
    429: "recognition API rate limit exceeded, please retry shortly",
    500: "recognition API internal error",
    503: "recognition API is warming up, please retry",
}


def _coerce_digit(value: object) -> int | None:
    if value is None:
        return None
    match = _DIGIT_RE.search(str(value))
    if match:
        return int(match.group(1))
    return None


def _coerce_float(value: object) -> float | None:
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def _parse_probabilities(raw: object) -> list[float] | None:
    if not isinstance(raw, dict):
        return None
    distribution = [0.0] * 10
    seen = False
    for key, value in raw.items():
        digit = _coerce_digit(key)
        score = _coerce_float(value)
        if digit is None or score is None:
            continue
        distribution[digit] = score
        seen = True
    return distribution if seen else None


class HFMnistApiRecognizer(BaseRecognizer):
    name = "hf-mnist-api"

    def __init__(self, settings: Settings) -> None:
        base = (settings.MODEL_API_URL or "").strip().rstrip("/")
        if base and not base.endswith("/predict"):
            base = f"{base}/api/v1/predict"
        self._url = base
        self._api_key = settings.MODEL_API_KEY
        self._timeout = settings.MODEL_TIMEOUT
        self.model_version = settings.MODEL_VERSION

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self._api_key:
            headers["X-API-Key"] = self._api_key
        return headers

    async def predict(self, images: list[bytes]) -> list[DigitPrediction]:
        if not self._url:
            raise RecognitionError("MODEL_API_URL is not configured")
        if not self._api_key:
            raise RecognitionError("MODEL_API_KEY is not configured")

        results: list[DigitPrediction] = []
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                for image in images:
                    response = await client.post(
                        self._url,
                        headers=self._headers(),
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
        if not isinstance(payload, dict):
            raise RecognitionError("recognition API returned an unexpected response")

        distribution = _parse_probabilities(payload.get("probabilities"))
        predicted = _coerce_digit(payload.get("prediction"))
        if predicted is None and distribution is not None:
            predicted = distribution.index(max(distribution))
        if predicted is None:
            raise RecognitionError("could not parse a digit from the recognition API response")

        confidence = _coerce_float(payload.get("confidence"))
        if confidence is None and distribution is not None:
            confidence = distribution[predicted]

        return DigitPrediction(
            predicted_digit=predicted,
            confidence=confidence if confidence is not None else 0.0,
            distribution=distribution,
        )
