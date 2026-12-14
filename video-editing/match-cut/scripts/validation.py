"""Input contract for match-cut analysis. Collects every violation instead of stopping at the first."""
from __future__ import annotations

import math
from typing import Any

from .rules import parse_colour

MAX_SHOTS = 2000
MAX_LIST = 64
_TOP = {"title", "frame_rate", "context", "shots", "duration", "schema_version"}
_SHOT = {"id", "label", "time_seconds", "features", "intentional_contrast", "start", "end", "start_seconds",
         "end_seconds", "duration", "note"}
_FEATURES = {"shape_tags", "subject_ids", "semantic_tags", "audio_motifs", "center", "scale", "composition",
             "dominant_colours", "action_phase", "motion_vector", "eyeline_vector", "eyeline_target", "framing"}
_LISTS = ("shape_tags", "subject_ids", "semantic_tags", "audio_motifs")


def _number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _pair(v: Any, lo: float | None = None, hi: float | None = None) -> bool:
    return isinstance(v, list) and len(v) == 2 and all(_number(z) and (lo is None or lo <= z <= hi) for z in v)


def validate_sequence(s: Any) -> list[str]:
    """Return every contract violation found in ``s``; an empty list means valid."""
    errors: list[str] = []
    if not isinstance(s, dict):
        return ["input must be a JSON object"]
    for key in sorted(set(s) - _TOP):
        errors.append(f"unknown top-level key: {key}")
    if not isinstance(s.get("title"), str) or not s["title"].strip():
        errors.append("title must be a non-empty string")
    if "frame_rate" in s and not (_number(s["frame_rate"]) and 0 < s["frame_rate"] <= 240):
        errors.append("frame_rate must be a number from 0 to 240")
    if "context" in s and not isinstance(s["context"], str):
        errors.append("context must be a string")
    shots = s.get("shots")
    if not isinstance(shots, list) or len(shots) < 2:
        return errors + ["shots must contain at least two entries"]
    if len(shots) > MAX_SHOTS:
        return errors + [f"shots supports at most {MAX_SHOTS} entries"]
    ids: set[str] = set()
    last = -math.inf
    for i, x in enumerate(shots):
        if not isinstance(x, dict) or not isinstance(x.get("id"), str) or not x["id"].strip():
            errors.append(f"shots[{i}] requires id")
            continue
        sid = x["id"]
        for key in sorted(set(x) - _SHOT):
            errors.append(f"{sid}: unknown key {key}")
        if sid in ids:
            errors.append("duplicate shot id: " + sid)
        ids.add(sid)
        t = x.get("time_seconds")
        if t is not None:
            if not _number(t) or t < 0:
                errors.append(f"{sid}.time_seconds invalid")
            elif t < last:
                errors.append("shot timestamps must be ordered")
            else:
                last = t
        if "intentional_contrast" in x and not isinstance(x["intentional_contrast"], bool):
            errors.append(f"{sid}.intentional_contrast must be true or false")
        f = x.get("features", {})
        if not isinstance(f, dict):
            errors.append(f"{sid}.features must be object")
            continue
        for key in sorted(set(f) - _FEATURES):
            errors.append(f"{sid}.features: unknown key {key}")
        if "center" in f and f["center"] is not None and not _pair(f["center"], 0, 1):
            errors.append(f"{sid}.center must be a pair of numbers from 0 to 1")
        for key in ("motion_vector", "eyeline_vector"):
            if f.get(key) is not None and not _pair(f[key]):
                errors.append(f"{sid}.{key} must be finite pair")
        for key in ("scale", "action_phase"):
            v = f.get(key)
            if v is not None and (not _number(v) or not 0 <= v <= 1):
                errors.append(f"{sid}.{key} must be 0..1")
        for key in _LISTS:
            v = f.get(key, [])
            if not isinstance(v, list) or len(v) > MAX_LIST or any(not isinstance(z, str) or not z.strip() for z in v):
                errors.append(f"{sid}.{key} must be string array")
        for key in ("eyeline_target", "framing"):
            if f.get(key) is not None and (not isinstance(f[key], str) or not f[key].strip()):
                errors.append(f"{sid}.{key} must be a non-empty string")
        comp = f.get("composition")
        if comp is not None and (not isinstance(comp, dict) or any(not _number(v) or not 0 <= v <= 1 for v in comp.values())):
            errors.append(f"{sid}.composition must map names to numbers from 0 to 1")
        cols = f.get("dominant_colours")
        if cols is not None:
            if not isinstance(cols, list) or len(cols) > MAX_LIST:
                errors.append(f"{sid}.dominant_colours must be a list of #RRGGBB values")
            else:
                for c in cols:
                    try:
                        parse_colour(c)
                    except ValueError:
                        errors.append(f"{sid}.dominant_colours must use #RRGGBB")
                        break
    return errors
