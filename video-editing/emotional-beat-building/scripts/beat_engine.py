"""Validation and normalisation of human-authored emotional beats."""
from __future__ import annotations
import math
from typing import Any

def _finite_number(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)

def normalize_sections(project: dict[str, Any]) -> list[dict[str, Any]]:
    raw = project.get("sections", [])
    if not isinstance(raw, list):
        raise ValueError("sections must be a list.")
    duration = project["duration_seconds"]
    output, seen = [], set()
    previous_end = 0.0
    for index, section in enumerate(raw):
        if not isinstance(section, dict):
            raise ValueError(f"Section {index} must be an object.")
        ident = section.get("id")
        start, end = section.get("start_seconds"), section.get("end_seconds")
        if not isinstance(ident, str) or not ident.strip() or ident in seen:
            raise ValueError(f"Section {index} needs a unique, non-empty id.")
        if not _finite_number(start) or not _finite_number(end) or start < 0 or end <= start or end > duration:
            raise ValueError(f"Section {ident} has invalid boundaries.")
        if index and start < previous_end:
            raise ValueError("Sections must be ordered and must not overlap.")
        if "purpose" in section and not isinstance(section["purpose"], str):
            raise ValueError(f"Section {ident}.purpose must be a string.")
        seen.add(ident)
        output.append({**section, "start_seconds": float(start), "end_seconds": float(end),
                       "duration_seconds": float(end-start)})
        previous_end = end
    return output

def normalize_beats(project: dict[str, Any]) -> list[dict[str, Any]]:
    if not isinstance(project, dict):
        raise ValueError("Project must be a JSON object.")
    title, duration = project.get("title"), project.get("duration_seconds")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string.")
    if not _finite_number(duration) or duration <= 0:
        raise ValueError("duration_seconds must be a finite positive number.")
    if "context" in project and not isinstance(project["context"], str):
        raise ValueError("context must be a string.")
    resolution = project.get("intended_resolution")
    allowed_resolutions = {"release", "resolved", "unresolved", "ambiguous", "cyclical", "open"}
    if resolution is not None and (not isinstance(resolution, str) or resolution not in allowed_resolutions):
        raise ValueError("intended_resolution has an unsupported value.")
    raw = project.get("beats")
    if not isinstance(raw, list) or not raw:
        raise ValueError("beats must be a non-empty list.")
    beats, seen = [], set()
    previous_start = previous_end = 0.0
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ValueError(f"Beat {index} must be an object.")
        beat = dict(item)
        ident = beat.get("id")
        if not isinstance(ident, str) or not ident.strip() or ident in seen:
            raise ValueError(f"Beat {index} needs a unique, non-empty id.")
        seen.add(ident)
        start, end = beat.get("start_seconds"), beat.get("end_seconds")
        if not _finite_number(start) or not _finite_number(end):
            raise ValueError(f"{ident} boundaries must be finite numbers.")
        if start < 0 or end <= start or end > duration:
            raise ValueError(f"{ident} has invalid boundaries for the sequence duration.")
        if index and (start < previous_start or start < previous_end):
            raise ValueError("Beats must be ordered and must not overlap.")
        emotions = beat.get("emotions")
        if not isinstance(emotions, list) or not emotions or any(not isinstance(x, str) or not x.strip() for x in emotions):
            raise ValueError(f"{ident}.emotions must contain one or more non-empty labels.")
        normalized = [x.strip().casefold() for x in emotions]
        if len(set(normalized)) != len(normalized):
            raise ValueError(f"{ident}.emotions must not contain duplicate labels.")
        intensity = beat.get("intensity")
        if not _finite_number(intensity) or not 0 <= intensity <= 10:
            raise ValueError(f"{ident}.intensity must be a finite number from 0 to 10.")
        for field in ("performance", "visual_cues", "sound_cues"):
            if field in beat and not isinstance(beat[field], list):
                raise ValueError(f"{ident}.{field} must be a list.")
        for field in ("visual_cues", "sound_cues"):
            if any(not isinstance(x, str) or not x.strip() for x in beat.get(field, [])):
                raise ValueError(f"{ident}.{field} entries must be non-empty strings.")
        for field in ("purpose", "narrative_function", "transition_rationale"):
            if field in beat and not isinstance(beat[field], str):
                raise ValueError(f"{ident}.{field} must be a string.")
        relationship = beat.get("audiovisual_relationship", "unspecified")
        if not isinstance(relationship, str) or relationship not in {"reinforces", "counterpoint", "complicates", "unspecified"}:
            raise ValueError(f"{ident}.audiovisual_relationship has an unsupported value.")
        for marker in beat.get("performance", []):
            if not isinstance(marker, dict):
                raise ValueError(f"{ident}.performance entries must be objects.")
            t, kind = marker.get("time_seconds"), marker.get("type")
            if not _finite_number(t) or not start <= t <= end:
                raise ValueError(f"Performance marker in {ident} must fall inside its beat.")
            if not isinstance(kind, str) or not kind.strip():
                raise ValueError(f"Performance marker in {ident} needs a type.")
            d = marker.get("duration_seconds", 0)
            if not _finite_number(d) or d < 0 or t + d > end:
                raise ValueError(f"Performance marker in {ident} has invalid duration within its beat.")
            if "note" in marker and not isinstance(marker["note"], str):
                raise ValueError(f"Performance marker note in {ident} must be a string.")
        beat["emotions"] = normalized
        beat["duration_seconds"] = float(end-start)
        beat["start_seconds"], beat["end_seconds"] = float(start), float(end)
        beat["intensity"] = float(intensity)
        beat["audiovisual_relationship"] = relationship
        beats.append(beat)
        previous_start, previous_end = start, end
    return beats

def index_beats(beats: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {beat["id"]: beat for beat in beats}
