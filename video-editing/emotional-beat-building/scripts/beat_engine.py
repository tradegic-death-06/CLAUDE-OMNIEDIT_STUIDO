"""Validation and normalisation of human-authored emotional beats."""
from __future__ import annotations

from typing import Any


def normalize_beats(project: dict[str, Any]) -> list[dict[str, Any]]:
    if not isinstance(project, dict):
        raise ValueError("Project must be a JSON object.")
    title = project.get("title")
    duration = project.get("duration_seconds")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string.")
    if isinstance(duration, bool) or not isinstance(duration, (int, float)) or duration <= 0:
        raise ValueError("duration_seconds must be a positive number.")
    raw = project.get("beats")
    if not isinstance(raw, list) or not raw:
        raise ValueError("beats must be a non-empty list.")
    beats = []
    seen = set()
    previous_start = -1.0
    previous_end = 0.0
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ValueError(f"Beat {index} must be an object.")
        beat = dict(item)
        ident = beat.get("id")
        if not isinstance(ident, str) or not ident.strip() or ident in seen:
            raise ValueError(f"Beat {index} needs a unique, non-empty id.")
        seen.add(ident)
        start, end = beat.get("start_seconds"), beat.get("end_seconds")
        for name, value in (("start_seconds", start), ("end_seconds", end)):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{ident}.{name} must be numeric.")
        if start < 0 or end <= start or end > duration:
            raise ValueError(f"{ident} has invalid boundaries for the sequence duration.")
        if start < previous_start or start < previous_end:
            raise ValueError("Beats must be ordered and must not overlap.")
        emotions = beat.get("emotions")
        if not isinstance(emotions, list) or not emotions or any(not isinstance(x, str) or not x.strip() for x in emotions):
            raise ValueError(f"{ident}.emotions must contain one or more non-empty labels.")
        if len(set(x.casefold() for x in emotions)) != len(emotions):
            raise ValueError(f"{ident}.emotions must not contain duplicate labels.")
        intensity = beat.get("intensity")
        if isinstance(intensity, bool) or not isinstance(intensity, (int, float)) or not 0 <= intensity <= 10:
            raise ValueError(f"{ident}.intensity must be between 0 and 10.")
        for field in ("performance", "visual_cues", "sound_cues"):
            if field in beat and not isinstance(beat[field], list):
                raise ValueError(f"{ident}.{field} must be a list.")
        for marker in beat.get("performance", []):
            if not isinstance(marker, dict):
                raise ValueError(f"{ident}.performance entries must be objects.")
            t = marker.get("time_seconds")
            if isinstance(t, bool) or not isinstance(t, (int, float)) or not start <= t <= end:
                raise ValueError(f"Performance marker in {ident} must fall inside its beat.")
            if not isinstance(marker.get("type"), str) or not marker["type"].strip():
                raise ValueError(f"Performance marker in {ident} needs a type.")
            d = marker.get("duration_seconds", 0)
            if isinstance(d, bool) or not isinstance(d, (int, float)) or d < 0 or t + d > duration:
                raise ValueError(f"Performance marker in {ident} has invalid duration.")
        beat["emotions"] = [x.strip().casefold() for x in emotions]
        beat["duration_seconds"] = float(end - start)
        beat["start_seconds"] = float(start)
        beat["end_seconds"] = float(end)
        beat["intensity"] = float(intensity)
        beats.append(beat)
        previous_start, previous_end = start, end
    return beats


def index_beats(beats: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {beat["id"]: beat for beat in beats}
