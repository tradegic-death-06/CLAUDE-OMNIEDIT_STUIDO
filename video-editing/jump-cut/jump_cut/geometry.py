"""Picture-side measurements for a cut between two segments.

All distances are in frame heights, so a value of 0.05 means the subject moved by
5 % of the frame height regardless of resolution or aspect ratio.
"""
from __future__ import annotations

import math
from typing import Any


def displacement(a: dict[str, Any], b: dict[str, Any], aspect: float) -> float | None:
    """Distance between the two subject centres, in frame heights."""
    sa, sb = a.get("subject"), b.get("subject")
    if not sa or not sb:
        return None
    return math.hypot((sb["cx"] - sa["cx"]) * aspect, sb["cy"] - sa["cy"])


def scale_change(a: dict[str, Any], b: dict[str, Any]) -> float | None:
    """Relative size change of the subject: 0 = identical size, 0.25 = 25 % larger or smaller."""
    sa, sb = a.get("subject"), b.get("subject")
    if not sa or not sb:
        return None
    larger, smaller = max(sa["height"], sb["height"]), min(sa["height"], sb["height"])
    return larger / smaller - 1.0


def angle_delta(a: dict[str, Any], b: dict[str, Any]) -> float | None:
    """Smallest difference between two camera bearings, 0 to 180 degrees."""
    if "camera_angle_deg" not in a or "camera_angle_deg" not in b:
        return None
    difference = abs(a["camera_angle_deg"] - b["camera_angle_deg"]) % 360
    return min(difference, 360 - difference)


def same_setup(a: dict[str, Any], b: dict[str, Any]) -> bool | None:
    """True when both segments come from one camera position and lens, None when unknown."""
    key_a = a.get("setup_id", a.get("source_id"))
    key_b = b.get("setup_id", b.get("source_id"))
    if key_a is None or key_b is None:
        return None
    return key_a == key_b


def source_gap(a: dict[str, Any], b: dict[str, Any]) -> float | None:
    """Source seconds skipped by the cut (negative when the same source repeats)."""
    if "source_in" not in a or "source_in" not in b or a.get("source_id") != b.get("source_id"):
        return None
    return b["source_in"] - a["source_out"]


def max_punch_in(resolution: dict[str, int] | None, frame: dict[str, float]) -> float | None:
    """Largest digital zoom before the source has fewer pixels than the delivery frame."""
    if not resolution:
        return None
    return min(resolution["width"] / frame["width"], resolution["height"] / frame["height"])


def plan_punch_in(a: dict[str, Any], b: dict[str, Any], frame: dict[str, float],
                  profile: dict[str, Any]) -> dict[str, Any] | None:
    """Choose which segment to enlarge and by how much so the cut reads as a reframe.

    The segment with the larger subject is enlarged: that widens the size ratio.
    Returns None when the cut already differs enough, or when sizes are unknown.
    """
    current = scale_change(a, b)
    if current is None:
        return None
    needed = profile["visual"]["min_scale_change"]
    if current >= needed:
        return None
    target = b if b["subject"]["height"] >= a["subject"]["height"] else a
    other = a if target is b else b
    ratio_now = target["subject"]["height"] / other["subject"]["height"]
    chosen, result = None, current
    for step in profile["punch_in_steps"]:
        result = ratio_now * step - 1.0
        chosen = step
        if result >= needed:
            break
    assert chosen is not None
    total = target["applied_scale"] * chosen
    limit = max_punch_in(target.get("source_resolution"), frame)
    return {
        "segment": target["id"],
        "scale_factor": chosen,
        "resulting_scale_change": round(result, 3),
        "reaches_target": result >= needed,
        "resulting_applied_scale": round(total, 3),
        "source_limit": round(limit, 3) if limit is not None else None,
        "upscales_source": bool(limit is not None and total > limit + 1e-9),
        "crops_subject": target["subject"]["height"] * chosen > profile["visual"]["max_subject_height"],
    }
