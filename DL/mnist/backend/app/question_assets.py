"""Visual diagrams for The Observer questions (spec PART 3.4).

The Observer category explicitly requires real figures rather than text-only
prompts ("The questions in this category must use actual visual diagrams").

Each diagram is a small, deterministic SVG generated here, so the source of
truth stays version-controlled Python instead of opaque binary assets. The
seeder (``app.seed``) publishes them to object storage and records the resulting
URL on ``question.image_path``; the frontend already renders ``image_path``.
"""

from __future__ import annotations

INK = "#1f2937"

# Standard die pip positions as fractions of the face, per pip face value.
_PIPS: dict[int, list[tuple[float, float]]] = {
    1: [(0.5, 0.5)],
    2: [(0.28, 0.28), (0.72, 0.72)],
    3: [(0.28, 0.28), (0.5, 0.5), (0.72, 0.72)],
    4: [(0.28, 0.28), (0.72, 0.28), (0.28, 0.72), (0.72, 0.72)],
    5: [(0.28, 0.28), (0.72, 0.28), (0.5, 0.5), (0.28, 0.72), (0.72, 0.72)],
    6: [(0.28, 0.24), (0.72, 0.24), (0.28, 0.5), (0.72, 0.5), (0.28, 0.76), (0.72, 0.76)],
}


def _svg(width: float, height: float, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.0f} {height:.0f}" role="img">'
        f'<rect width="{width:.0f}" height="{height:.0f}" fill="#ffffff"/>'
        f"{body}</svg>"
    )


def _grid_svg(cols: int, rows: int, cell: int = 56, margin: int = 10) -> str:
    """A plain ``cols × rows`` lattice of unit squares."""
    width = cols * cell + 2 * margin
    height = rows * cell + 2 * margin
    parts: list[str] = []
    for c in range(cols + 1):
        x = margin + c * cell
        parts.append(
            f'<line x1="{x}" y1="{margin}" x2="{x}" y2="{margin + rows * cell}" '
            f'stroke="{INK}" stroke-width="3"/>'
        )
    for r in range(rows + 1):
        y = margin + r * cell
        parts.append(
            f'<line x1="{margin}" y1="{y}" x2="{margin + cols * cell}" y2="{y}" '
            f'stroke="{INK}" stroke-width="3"/>'
        )
    return _svg(width, height, "".join(parts))


def _lerp(
    a: tuple[float, float], b: tuple[float, float], t: float
) -> tuple[float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _face(
    corners: tuple[
        tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float]
    ],
    cols: int,
    rows: int,
    fill: str,
) -> str:
    """A shaded, subdivided parallelogram face.

    ``corners`` are ordered (origin, +u, +u+v, +v).
    """
    p00, p10, p11, p01 = corners
    points = " ".join(f"{x:.1f},{y:.1f}" for x, y in (p00, p10, p11, p01))
    parts = [f'<polygon points="{points}" fill="{fill}" stroke="{INK}" stroke-width="3"/>']
    for k in range(1, cols):
        t = k / cols
        a, b = _lerp(p00, p10, t), _lerp(p01, p11, t)
        parts.append(
            f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
            f'stroke="{INK}" stroke-width="2"/>'
        )
    for k in range(1, rows):
        t = k / rows
        a, b = _lerp(p00, p01, t), _lerp(p10, p11, t)
        parts.append(
            f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
            f'stroke="{INK}" stroke-width="2"/>'
        )
    return "".join(parts)


def _painted_cube_svg(side: int = 130, ox: int = 52, oy: int = 34, margin: int = 10) -> str:
    """An isometric 3×3×3 cube (each visible face split into nine small cubes)."""
    x0, y0 = margin, margin + oy
    a = (x0, y0)
    b = (x0 + side, y0)
    c = (x0 + side, y0 + side)
    d = (x0, y0 + side)
    a2 = (x0 + ox, margin)
    b2 = (x0 + side + ox, margin)
    c2 = (x0 + side + ox, margin + side)
    width = x0 + side + ox + margin
    height = y0 + side + margin
    body = (
        _face((a, b, b2, a2), 3, 3, "#e5e7eb")  # top
        + _face((b, c, c2, b2), 3, 3, "#cbd5e1")  # right
        + _face((a, b, c, d), 3, 3, "#f8fafc")  # front
    )
    return _svg(width, height, body)


def _die_net_svg(cell: int = 58, margin: int = 8) -> str:
    """A standard die net; folding it makes opposite faces sum to seven."""
    layout: dict[int, tuple[int, int]] = {
        1: (1, 0),
        3: (0, 1),
        2: (1, 1),
        4: (2, 1),
        6: (1, 2),
        5: (1, 3),
    }
    width = 3 * cell + 2 * margin
    height = 4 * cell + 2 * margin
    parts: list[str] = []
    radius = cell * 0.08
    for value, (col, row) in layout.items():
        x = margin + col * cell
        y = margin + row * cell
        parts.append(
            f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="6" '
            f'fill="#ffffff" stroke="{INK}" stroke-width="3"/>'
        )
        for fx, fy in _PIPS[value]:
            parts.append(
                f'<circle cx="{x + cell * fx:.1f}" cy="{y + cell * fy:.1f}" '
                f'r="{radius:.1f}" fill="{INK}"/>'
            )
    return _svg(width, height, "".join(parts))


# question id -> (filename, svg markup)
DIAGRAMS: dict[str, tuple[str, str]] = {
    "V01": ("v01-3x3-grid.svg", _grid_svg(3, 3)),
    "V02": ("v02-painted-cube.svg", _painted_cube_svg()),
    "V03": ("v03-2x3-grid.svg", _grid_svg(3, 2)),
    "V04": ("v04-4x4-grid.svg", _grid_svg(4, 4)),
    "V05": ("v05-die-net.svg", _die_net_svg()),
}
