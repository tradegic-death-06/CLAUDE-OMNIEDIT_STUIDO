"""Strict validation and normalisation of shot annotations."""
from __future__ import annotations

import math
from typing import Any

from .errors import InputError
from .vocab import EMOTIONS

NUMERIC = {"energy": (0, None), "brightness": (0, 1), "visual_density": (0, 1), "loudness_db": (None, None),
           "rhythm_rate": (0, None), "annotation_confidence": (0, 1), "pause_before": (0, None),
           "audio_intensity": (0, None)}
TEXT = {"mood", "tone", "context", "shot_scale", "framing", "colour", "composition", "sound_state",
        "narrative_function", "intended_impact", "visual_motif", "audio_motif", "rhythm_pattern", "scene"}
CORE = {"id", "start", "end"}
SHARED = {"start_seconds", "end_seconds", "time_seconds", "duration", "duration_seconds", "frame_rate", "tags", "features", "audio"}
SHOT_KEYS = CORE | set(NUMERIC) | TEXT | {"emotion", "annotations"} | SHARED
EPS = 1e-6


def num(value: Any, name: str, lo: float | None = None, hi: float | None = None, exclusive_lo: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError(f"{name} must be a finite number")
    value = float(value)
    if lo is not None and (value <= lo if exclusive_lo else value < lo):
        raise InputError(f"{name} must be {'>' if exclusive_lo else '>='} {lo}")
    if hi is not None and value > hi:
        raise InputError(f"{name} must be <= {hi}")
    return value


def validate_shot(raw: Any, index: int) -> dict:
    if not isinstance(raw, dict):
        raise InputError(f"shots[{index}] must be an object")
    sid = raw.get("id")
    if not isinstance(sid, str) or not sid.strip():
        raise InputError(f"shots[{index}].id must be unique non-empty text")
    extra = sorted(set(raw) - SHOT_KEYS)
    if extra:
        raise InputError(f"{sid}: unknown field(s): {', '.join(extra)}")
    shot: dict[str, Any] = {"id": sid, "start": num(raw.get("start"), f"{sid}.start", 0),
                            "end": num(raw.get("end"), f"{sid}.end", 0)}
    if shot["end"] <= shot["start"]:
        raise InputError(f"{sid}: end must exceed start")
    shot["duration"] = shot["end"] - shot["start"]
    for key, (lo, hi) in NUMERIC.items():
        if key in raw:
            shot[key] = num(raw[key], f"{sid}.{key}", lo, hi)
    for key in TEXT:
        if key in raw:
            if not isinstance(raw[key], str) or not raw[key].strip():
                raise InputError(f"{sid}.{key} must be non-empty text")
            shot[key] = raw[key].strip().lower()
    if "emotion" in raw:
        emotion = raw["emotion"].strip().lower() if isinstance(raw["emotion"], str) else None
        if emotion not in EMOTIONS:
            raise InputError(f"{sid}.emotion is unsupported (use one of: {', '.join(sorted(EMOTIONS))})")
        shot["emotion"] = emotion
    if "annotations" in raw and not isinstance(raw["annotations"], dict):
        raise InputError(f"{sid}.annotations must be an object")
    return shot


def validate(data: Any) -> list[dict]:
    if not isinstance(data, dict):
        raise InputError("input must be a JSON object")
    shots_raw = data.get("shots")
    if not isinstance(shots_raw, list) or len(shots_raw) < 2:
        raise InputError("input requires at least two shots")
    project = data.get("project", "Untitled")
    if not isinstance(project, str) or not project.strip():
        raise InputError("project must be non-empty text")
    shots, seen, errors = [], set(), []
    for i, raw in enumerate(shots_raw):
        try:
            shot = validate_shot(raw, i)
        except InputError as exc:
            errors.append(str(exc))
            continue
        if shot["id"] in seen:
            errors.append(f"duplicate shot id: {shot['id']}")
            continue
        seen.add(shot["id"])
        if shots and shot["start"] < shots[-1]["end"] - EPS:
            errors.append(f"{shot['id']}: shots must be chronological and non-overlapping")
            continue
        shot["gap_before"] = round(shot["start"] - shots[-1]["end"], 6) if shots else 0.0
        shots.append(shot)
    if errors:
        more = f" (and {len(errors) - 20} more)" if len(errors) > 20 else ""
        raise InputError("; ".join(errors[:20]) + more)
    return shots


def frame_rate(data: dict) -> float | None:
    fr = data.get("frame_rate")
    return None if fr is None else num(fr, "frame_rate", 0, 1000, exclusive_lo=True)
