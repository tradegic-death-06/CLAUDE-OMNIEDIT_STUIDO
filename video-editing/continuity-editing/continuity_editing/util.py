"""Small strict value checks used by every continuity-editing module."""
from __future__ import annotations

import math
from typing import Any

from .errors import InputError


def num(value: Any, name: str, lo: float | None = None, hi: float | None = None,
        *, exclusive_lo: bool = False) -> float:
    """Return ``value`` as a finite float inside the given bounds.

    Booleans and numeric strings are rejected on purpose: ``True`` is an ``int`` in
    Python and ``"3"`` would hide a unit or export error.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError(f"{name} must be a finite number")
    number = float(value)
    if lo is not None and (number < lo or (exclusive_lo and number == lo)):
        comparison = ">" if exclusive_lo else ">="
        raise InputError(f"{name} must be {comparison} {lo}")
    if hi is not None and number > hi:
        raise InputError(f"{name} must be <= {hi}")
    return number


def integer(value: Any, name: str, lo: int = 1, hi: int = 100_000) -> int:
    """Return a bounded integer; floats with a fractional part are rejected."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"{name} must be an integer")
    if isinstance(value, float) and (not math.isfinite(value) or value != int(value)):
        raise InputError(f"{name} must be an integer")
    number = int(value)
    if number < lo or number > hi:
        raise InputError(f"{name} must be between {lo} and {hi}")
    return number


def text(value: Any, name: str) -> str:
    """Return non-empty text."""
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{name} must be non-empty text")
    return value


def choice(value: Any, name: str, allowed: tuple[str, ...]) -> str:
    """Return ``value`` when it is one of ``allowed``."""
    if not isinstance(value, str) or value not in allowed:
        raise InputError(f"{name} must be one of: {', '.join(allowed)}")
    return value


def unknown_keys(mapping: dict, allowed: set[str], name: str) -> None:
    """Reject misspelt keys instead of silently ignoring them."""
    extra = set(mapping) - allowed
    if extra:
        raise InputError(f"{name} has unknown keys: {', '.join(sorted(extra))}")


def clamp01(value: float) -> float:
    """Limit ``value`` to the closed interval 0..1."""
    return max(0.0, min(1.0, value))
