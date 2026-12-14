"""Similarity rules between the annotated features of two shots.

Each rule returns a score from 0 (no correspondence) to 1 (identical) or ``None``
when either shot lacks the annotation. Rules are symmetric: swapping the shots
never changes the score.
"""
from __future__ import annotations

import math
from typing import Any

FRAMING_ORDER = ("extreme_wide", "wide", "medium_wide", "medium", "medium_close", "close_up", "extreme_close_up")
FRAMING_ALIASES = {"close": "close_up", "extreme_close": "extreme_close_up", "ecu": "extreme_close_up",
                   "cu": "close_up", "mcu": "medium_close", "ws": "wide", "ews": "extreme_wide"}

POSITION_FREE, POSITION_FULL = 0.05, 0.35      # distance between matched centres, in frame widths
DIRECTION_FREE_DEG, DIRECTION_FULL_DEG = 15.0, 135.0
COLOUR_FREE_DE, COLOUR_FULL_DE = 5.0, 50.0     # CIE76 colour difference


def ramp(value: float, free: float, full: float) -> float:
    """0 up to ``free``, 1 from ``full``, linear between."""
    if value <= free:
        return 0.0
    if value >= full:
        return 1.0
    return (value - free) / (full - free)


def jac(a: Any, b: Any) -> float:
    """Jaccard overlap of two collections (0 when both are empty)."""
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 0.0


def num(a: float | None, b: float | None, tolerance: float = 0.35) -> float | None:
    """Linear closeness of two numbers on a 0..1 scale; 0 once they differ by ``tolerance``."""
    if a is None or b is None:
        return None
    return max(0.0, 1.0 - abs(a - b) / max(tolerance, 1e-9))


def angle_between(a: list[float], b: list[float]) -> float | None:
    """Angle in degrees between two vectors, or ``None`` if either has no length."""
    na, nb = math.hypot(*a), math.hypot(*b)
    if not na or not nb:
        return None
    cosine = max(-1.0, min(1.0, (a[0] * b[0] + a[1] * b[1]) / (na * nb)))
    return math.degrees(math.acos(cosine))


def vec(a: list[float] | None, b: list[float] | None) -> float | None:
    """Direction agreement: 1 within 15 degrees, 0 from 135 degrees, linear between."""
    if a is None or b is None:
        return None
    angle = angle_between(a, b)
    return None if angle is None else 1.0 - ramp(angle, DIRECTION_FREE_DEG, DIRECTION_FULL_DEG)


def point(a: list[float] | None, b: list[float] | None) -> float | None:
    """Closeness of two normalised centres: 1 within 5 percent of the frame width, 0 from 35 percent."""
    if a is None or b is None:
        return None
    return 1.0 - ramp(math.dist(a, b), POSITION_FREE, POSITION_FULL)


def framing_index(label: str) -> int | None:
    label = FRAMING_ALIASES.get(label, label)
    return FRAMING_ORDER.index(label) if label in FRAMING_ORDER else None


def framing(a: str | None, b: str | None) -> float | None:
    """Shot-size agreement: 1 for the same size, minus a third per step, 0 from three steps."""
    if a is None or b is None:
        return None
    ia, ib = framing_index(a), framing_index(b)
    if ia is None or ib is None:
        return 1.0 if a == b else None
    return max(0.0, 1.0 - abs(ia - ib) / 3.0)


def parse_colour(value: str) -> tuple[int, int, int]:
    if not isinstance(value, str) or len(value) != 7 or value[0] != "#":
        raise ValueError("dominant colours must use #RRGGBB")
    try:
        return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]
    except ValueError:
        raise ValueError("dominant colours must use #RRGGBB") from None


def lab(rgb: tuple[int, int, int]) -> tuple[float, float, float]:
    """sRGB (0-255) to CIE L*a*b* under D65."""
    def lin(c: float) -> float:
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883

    def f(t: float) -> float:
        return t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def palette_distance(a: list[str], b: list[str]) -> float:
    """Mean nearest-colour CIE76 difference between two palettes, averaged over both directions."""
    la, lb = [lab(parse_colour(c)) for c in a], [lab(parse_colour(c)) for c in b]

    def one_way(src: list, dst: list) -> float:
        return sum(min(math.dist(x, y) for y in dst) for x in src) / len(src)
    return (one_way(la, lb) + one_way(lb, la)) / 2


def colours(a: list[str] | None, b: list[str] | None) -> float | None:
    """Palette similarity: 1 under a colour difference of 5, 0 from 50 (CIE76)."""
    if not a or not b:
        return None
    return 1.0 - ramp(palette_distance(a, b), COLOUR_FREE_DE, COLOUR_FULL_DE)
