"""MNIST-compatible preprocessing.

The raw input is a single 280x280 canvas drawn by the user (white background, black
ink). The output is a 28x28 grayscale image in the conventional MNIST polarity
(light digit on a black background), centered by center-of-mass.

Crucially this is **not** a naive full-image resize: we isolate the stroke, crop to
its bounding box, scale the longest side to a 20px box (as MNIST does), then center
by center of mass inside 28x28.

The raw drawing is never modified by this module; it only produces the derived image.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import io
from dataclasses import dataclass

import numpy as np
from PIL import Image, UnidentifiedImageError

OUTPUT_SIZE = 28
# MNIST normalizes each digit into a 20x20 box inside the 28x28 frame.
DIGIT_BOX = 20
# A canvas is considered (near) blank below this stroke coverage.
MIN_INK_RATIO = 0.005


class PreprocessError(ValueError):
    """Raised for invalid or unusable canvas images."""


@dataclass
class PreprocessResult:
    image: Image.Image              # 28x28 mode "L"
    png_bytes: bytes                # encoded 28x28 PNG
    array: np.ndarray               # float32 [0,1], MNIST polarity, shape (28,28)
    bbox: tuple[int, int, int, int] | None  # stroke bbox in the source canvas
    ink_ratio: float                # stroke coverage of the source canvas
    is_blank: bool


def decode_base64_image(data: str) -> bytes:
    """Decode a base64 PNG payload, tolerating a ``data:image/png;base64,`` prefix."""
    if not data:
        raise PreprocessError("empty image payload")
    payload = data
    if "," in data and data.strip().lower().startswith("data:"):
        payload = data.split(",", 1)[1]
    try:
        raw = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise PreprocessError("image payload is not valid base64") from exc
    if not raw:
        raise PreprocessError("image payload decoded to zero bytes")
    return raw


def load_canvas(raw: bytes) -> Image.Image:
    """Open arbitrary image bytes and return a grayscale (mode L) image."""
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise PreprocessError("payload is not a valid image") from exc
    return img.convert("L")


def hash_bytes(raw: bytes) -> str:
    """Stable content hash used for basic duplicate detection."""
    return hashlib.sha256(raw).hexdigest()


def _isolate_ink(gray: np.ndarray) -> tuple[np.ndarray, bool]:
    """Return an image where strokes are bright and background is dark.

    The second value reports whether we had to invert (i.e. light background).
    """
    inverted = bool(gray.mean() > 127)
    ink = (255.0 - gray) if inverted else gray.astype(np.float32)
    return ink.astype(np.float32), inverted


def _shift_no_wrap(canvas: np.ndarray, shift_y: int, shift_x: int) -> np.ndarray:
    """Translate a 2D array without wrapping ink around the borders."""
    h, w = canvas.shape
    out = np.zeros_like(canvas)
    ys = slice(max(0, shift_y), h + min(0, shift_y))
    yd = slice(max(0, -shift_y), h + min(0, -shift_y))
    xs = slice(max(0, shift_x), w + min(0, shift_x))
    xd = slice(max(0, -shift_x), w + min(0, -shift_x))
    out[yd, xd] = canvas[ys, xs]
    return out


def preprocess_canvas(raw: bytes) -> PreprocessResult:
    """Full 280x280 (or any size) -> centered 28x28 MNIST-style pipeline."""
    image = load_canvas(raw)
    gray = np.asarray(image, dtype=np.float32)

    ink, _inverted = _isolate_ink(gray)

    # Normalize contrast so thresholds behave across devices/anti-aliasing.
    ink_min = float(ink.min())
    ink_max = float(ink.max())
    if ink_max - ink_min < 30.0:
        return _blank_result(image)

    normalized = (ink - ink_min) / (ink_max - ink_min) * 255.0
    mask = normalized > 40.0

    ink_ratio = float(mask.mean())
    if not mask.any() or ink_ratio < MIN_INK_RATIO:
        return _blank_result(image, ink_ratio=ink_ratio)

    ys, xs = np.where(mask)
    top, bottom = int(ys.min()), int(ys.max()) + 1
    left, right = int(xs.min()), int(xs.max()) + 1
    bbox = (left, top, right, bottom)

    cropped = normalized[top:bottom, left:right]
    cropped_img = Image.fromarray(cropped.astype(np.uint8), mode="L")

    # Scale so the longest side fits the MNIST 20px digit box, preserving aspect ratio.
    h, w = cropped.shape
    scale = DIGIT_BOX / max(h, w)
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    resized = np.asarray(
        cropped_img.resize((new_w, new_h), resample=Image.LANCZOS), dtype=np.float32
    )

    # Place in a 28x28 frame, then center by center of mass.
    canvas = np.zeros((OUTPUT_SIZE, OUTPUT_SIZE), dtype=np.float32)
    top_off = (OUTPUT_SIZE - new_h) // 2
    left_off = (OUTPUT_SIZE - new_w) // 2
    canvas[top_off:top_off + new_h, left_off:left_off + new_w] = resized
    canvas = _center_by_mass(canvas)

    out_img = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8), mode="L")
    png = _encode_png(out_img)
    return PreprocessResult(
        image=out_img,
        png_bytes=png,
        array=(canvas / 255.0).astype(np.float32),
        bbox=bbox,
        ink_ratio=ink_ratio,
        is_blank=False,
    )


def _center_by_mass(canvas: np.ndarray) -> np.ndarray:
    total = float(canvas.sum())
    if total <= 0:
        return canvas
    size = canvas.shape[0]
    target = (size - 1) / 2.0
    ys, xs = np.indices(canvas.shape)
    com_y = float((canvas * ys).sum() / total)
    com_x = float((canvas * xs).sum() / total)
    shift_y = int(round(target - com_y))
    shift_x = int(round(target - com_x))
    return _shift_no_wrap(canvas, shift_y, shift_x)


def _blank_result(image: Image.Image, ink_ratio: float = 0.0) -> PreprocessResult:
    blank = Image.new("L", (OUTPUT_SIZE, OUTPUT_SIZE), color=0)
    return PreprocessResult(
        image=blank,
        png_bytes=_encode_png(blank),
        array=np.zeros((OUTPUT_SIZE, OUTPUT_SIZE), dtype=np.float32),
        bbox=None,
        ink_ratio=ink_ratio,
        is_blank=True,
    )


def _encode_png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()
