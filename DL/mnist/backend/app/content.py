"""Static category metadata.

Questions store the category *slug*; this module maps slugs to display metadata.
"""

from __future__ import annotations

CATEGORIES: list[dict[str, str]] = [
    {
        "slug": "thinker",
        "name": "The Thinker",
        "description": "Logic and riddles.",
        "icon": "brain",
    },
    {
        "slug": "mathematician",
        "name": "The Mathematician",
        "description": "Number patterns and sequences.",
        "icon": "sigma",
    },
    {
        "slug": "mathematicians-lab",
        "name": "The Mathematician's Lab",
        "description": "Equations and calculations.",
        "icon": "flask",
    },
    {
        "slug": "observer",
        "name": "The Observer",
        "description": "Visual and spatial reasoning.",
        "icon": "eye",
    },
    {
        "slug": "explorer",
        "name": "The Explorer",
        "description": "History and general knowledge.",
        "icon": "compass",
    },
    {
        "slug": "scientist",
        "name": "The Scientist",
        "description": "Science and technology.",
        "icon": "atom",
    },
    {
        "slug": "strategist",
        "name": "The Strategist",
        "description": "Probability and computer science.",
        "icon": "dice",
    },
]

CATEGORY_BY_SLUG: dict[str, dict[str, str]] = {c["slug"]: c for c in CATEGORIES}

DIFFICULTY_ORDER: dict[str, int] = {"easy": 1, "medium": 2, "hard": 3}
DIFFICULTY_LABEL: dict[str, str] = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}


def difficulty_range(difficulties: set[str]) -> str:
    known = sorted({d for d in difficulties if d in DIFFICULTY_ORDER}, key=DIFFICULTY_ORDER.get)
    if not known:
        return "—"
    if len(known) == 1:
        return DIFFICULTY_LABEL[known[0]]
    return f"{DIFFICULTY_LABEL[known[0]]}–{DIFFICULTY_LABEL[known[-1]]}"
