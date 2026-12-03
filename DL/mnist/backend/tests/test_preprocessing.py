"""Preprocessing and content-validation tests."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageDraw

from app.seed import validate_questions
from app.services.preprocessing import preprocess_canvas


def _canvas_with_stroke() -> bytes:
    img = Image.new("L", (280, 280), color=255)
    draw = ImageDraw.Draw(img)
    # A "1"-like vertical stroke, off-centre, to exercise bbox + centering.
    draw.line([(150, 60), (150, 220)], fill=0, width=16)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_preprocess_produces_centered_28x28() -> None:
    result = preprocess_canvas(_canvas_with_stroke())
    assert not result.is_blank
    assert result.image.size == (28, 28)
    assert result.array.shape == (28, 28)
    assert result.array.dtype == np.float32
    assert 0.0 <= float(result.array.min()) and float(result.array.max()) <= 1.0
    # The stroke should have been centred near the middle of the frame.
    ys, xs = np.where(result.array > 0.2)
    assert len(xs) > 0
    assert 8 <= float(xs.mean()) <= 20
    assert 8 <= float(ys.mean()) <= 20


def test_blank_canvas_is_flagged() -> None:
    img = Image.new("L", (280, 280), color=255)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    result = preprocess_canvas(buf.getvalue())
    assert result.is_blank
    assert float(result.array.max()) == 0.0


def test_seed_question_bank_is_valid() -> None:
    validate_questions()
