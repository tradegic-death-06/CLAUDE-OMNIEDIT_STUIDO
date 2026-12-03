"""Compatibility adapters from the shared Timeline contract to skill inputs."""
from __future__ import annotations

from typing import Any
from .validation import timeline_from_legacy


def adapt_shared_timeline(value: dict[str, Any], *, start_field: str = "start_seconds",
                          end_field: str = "end_seconds", duration_field: str = "duration_seconds",
                          time_field: str | None = None) -> dict[str, Any]:
    """Convert canonical or legacy timeline JSON into a skill's field convention.

    Original per-shot metadata and skill-specific top-level fields are preserved.
    Shared validation enforces unique IDs, finite non-negative boundaries,
    chronological ordering, and consistency with a declared duration.
    """
    if not isinstance(value, dict):
        raise ValueError("Timeline input must be an object")
    timeline = timeline_from_legacy(value)
    original = {str(item.get("id")): item for item in value.get("shots", [])}
    shots = []
    for shot in timeline.shots:
        item = dict(original[shot.id])
        item.update({"id": shot.id, start_field: shot.start, end_field: shot.end})
        if time_field:
            item[time_field] = shot.start
        shots.append(item)
    result = dict(value)
    result["title"] = timeline.title
    result["shots"] = shots
    result[duration_field] = timeline.duration if timeline.duration is not None else max(x.end for x in timeline.shots)
    if timeline.frame_rate is not None:
        result["frame_rate"] = timeline.frame_rate
    return result
