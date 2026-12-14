"""Strict value checks. Booleans and numeric strings are never accepted as numbers."""
from __future__ import annotations

import math
from typing import Any, Iterable

from .errors import EditorialError


def num(value: Any, path: str, *, minimum: float | None = None, maximum: float | None = None,
        exclusive_minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EditorialError(f"{path} must be a number")
    result = float(value)
    if not math.isfinite(result):
        raise EditorialError(f"{path} must be finite")
    if minimum is not None and result < minimum:
        raise EditorialError(f"{path} must be >= {minimum}")
    if exclusive_minimum is not None and result <= exclusive_minimum:
        raise EditorialError(f"{path} must be > {exclusive_minimum}")
    if maximum is not None and result > maximum:
        raise EditorialError(f"{path} must be <= {maximum}")
    return result


def integer(value: Any, path: str, *, minimum: int | None = None, maximum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise EditorialError(f"{path} must be an integer")
    if minimum is not None and value < minimum:
        raise EditorialError(f"{path} must be >= {minimum}")
    if maximum is not None and value > maximum:
        raise EditorialError(f"{path} must be <= {maximum}")
    return value


def text(value: Any, path: str, *, required: bool = False) -> str:
    if not isinstance(value, str):
        raise EditorialError(f"{path} must be a string")
    cleaned = value.strip()
    if required and not cleaned:
        raise EditorialError(f"{path} must be a non-empty string")
    return cleaned


def boolean(value: Any, path: str) -> bool:
    if not isinstance(value, bool):
        raise EditorialError(f"{path} must be true or false")
    return value


def choice(value: Any, path: str, allowed: Iterable[str]) -> str:
    options = sorted(allowed)
    if not isinstance(value, str) or value.strip().lower() not in options:
        raise EditorialError(f"{path} must be one of: {', '.join(options)}")
    return value.strip().lower()


def string_list(value: Any, path: str) -> list[str]:
    if not isinstance(value, list):
        raise EditorialError(f"{path} must be a list")
    out: list[str] = []
    for i, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            raise EditorialError(f"{path}[{i}] must be a non-empty string")
        cleaned = item.strip().lower()
        if cleaned not in out:
            out.append(cleaned)
    return out


def unknown_keys(data: dict, allowed: Iterable[str], path: str) -> None:
    extra = sorted(set(data) - set(allowed))
    if extra:
        raise EditorialError(f"{path} has unknown field(s): {', '.join(extra)}")


def clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def overlap_seconds(a0: float, a1: float, b0: float, b1: float) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0))
