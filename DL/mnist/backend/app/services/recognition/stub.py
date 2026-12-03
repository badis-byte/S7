"""Development-only stub recognizer.

Enabled **only** when ``MODEL_DEV_STUB=true`` (or ``MODEL_PROVIDER=stub``). It returns a
deterministic pseudo-prediction derived from the image bytes so the UI flow can be
tested without a real model. It is clearly identified: ``provider`` is reported as
``stub-dev`` and ``dev_stub`` is true in the API response, and confidence is 1.0 so it
is never confused with a genuine model result.
"""

from __future__ import annotations

import hashlib

from app.services.recognition.base import BaseRecognizer, DigitPrediction


class StubRecognizer(BaseRecognizer):
    name = "stub-dev"
    model_version = "stub-dev"
    is_dev_stub = True

    async def predict(self, images: list[bytes]) -> list[DigitPrediction]:
        predictions: list[DigitPrediction] = []
        for image in images:
            digest = hashlib.sha256(image).digest()
            digit = digest[0] % 10
            predictions.append(
                DigitPrediction(predicted_digit=digit, confidence=1.0, distribution=None)
            )
        return predictions
