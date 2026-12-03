"""Shared validation and normalization primitives."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any

class EditorialError(ValueError):
    """Raised when project metadata violates the editorial input contract."""

@dataclass(frozen=True)
class Candidate:
    asset: dict[str, Any]
    segment: dict[str, Any]
    score: float
    breakdown: dict[str, float]
    purpose: str
    warnings: tuple[str, ...]
    start: float
    end: float

def number(value: Any, field: str, *, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EditorialError(f"{field} must be a number")
    result = float(value)
    if minimum is not None and result < minimum:
        raise EditorialError(f"{field} must be >= {minimum}")
    return result

def require_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EditorialError(f"{field} must be a non-empty string")
    return value.strip()

def as_list(value: Any, field: str, *, optional: bool = False) -> list:
    if value is None and optional:
        return []
    if not isinstance(value, list):
        raise EditorialError(f"{field} must be a list")
    return value

def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))

def overlap(a0: float, a1: float, b0: float, b1: float) -> float:
    inter = max(0.0, min(a1, b1) - max(a0, b0))
    union = max(a1, b1) - min(a0, b0)
    return inter / union if union > 0 else 0.0
