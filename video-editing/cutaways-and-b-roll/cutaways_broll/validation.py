"""Strict validation and normalisation of project input."""
from __future__ import annotations

from typing import Any

from .errors import EditorialError
from .profiles import PROFILE_KEYS
from .util import (boolean, choice, num, string_list, text, unknown_keys)

NEED_TYPES = ("show_process", "show_subject", "establish_context", "illustrate_concept",
              "cover_edit", "show_detail", "support_mood", "unspecified")
PURPOSES = ("explanatory", "contextual", "action_coverage", "detail_insert",
            "cutaway_coverage", "emotional_atmospheric")
SHOT_TYPES = ("extreme_wide", "wide", "medium", "close_up", "extreme_close_up", "macro",
              "aerial", "pov", "insert")
FOOTAGE_KINDS = ("actual", "archive", "stock", "reconstruction", "ai_generated")
CLAIM_TYPES = ("none", "general", "specific_event", "allegation")
DEFECTS = ("shaky", "out_of_focus", "noisy", "watermark", "wrong_aspect", "interlaced", "clipped_highlights")
RIGHTS = ("cleared", "unknown", "restricted")
DIRECTIONS = ("left_to_right", "right_to_left", "toward_camera", "away_from_camera", "neutral")

TOP_KEYS = {"project", "a_roll", "b_roll"}
PROJECT_KEYS = {"title", "profile", "target_duration_seconds", "synonyms", "settings"}
SEGMENT_KEYS = {"segment_id", "start", "end", "topic", "visual_need", "need_type", "subjects", "location",
                "time_of_day", "screen_direction", "continuity_group", "edit_points", "claim_type", "protected"}
ASSET_KEYS = {"asset_id", "description", "duration", "subjects", "actions", "topics", "tags", "purpose",
              "location", "time_of_day", "screen_direction", "continuity_group", "shot_type", "footage_kind",
              "verified_context", "technical_quality", "defects", "rights", "usable_in", "usable_out",
              "source_file", "source_in", "source_out"}


def _obj(value: Any, path: str) -> dict:
    if not isinstance(value, dict):
        raise EditorialError(f"{path} must be an object")
    return value


def _optional_text(raw: dict, key: str, path: str) -> str:
    return text(raw[key], f"{path}.{key}").lower() if key in raw else ""


def validate_segment(raw: Any, index: int) -> dict:
    path = f"a_roll[{index}]"
    raw = _obj(raw, path)
    unknown_keys(raw, SEGMENT_KEYS, path)
    if "segment_id" not in raw:
        raise EditorialError(f"{path}.segment_id is required")
    sid = text(raw["segment_id"], f"{path}.segment_id", required=True)
    path = f"a_roll[{sid}]"
    for key in ("start", "end"):
        if key not in raw:
            raise EditorialError(f"{path}.{key} is required")
    start = num(raw["start"], f"{path}.start", minimum=0)
    end = num(raw["end"], f"{path}.end", minimum=0)
    if end <= start:
        raise EditorialError(f"{path}.end must be greater than start")
    points: list[float] = []
    if "edit_points" in raw:
        if not isinstance(raw["edit_points"], list):
            raise EditorialError(f"{path}.edit_points must be a list")
        for i, p in enumerate(raw["edit_points"]):
            v = num(p, f"{path}.edit_points[{i}]")
            if not start <= v <= end:
                raise EditorialError(f"{path}.edit_points[{i}] must fall within the segment ({start}-{end})")
            points.append(v)
    return {
        "segment_id": sid, "start": start, "end": end,
        "topic": _optional_text(raw, "topic", path),
        "visual_need": _optional_text(raw, "visual_need", path),
        "need_type": choice(raw.get("need_type", "unspecified"), f"{path}.need_type", NEED_TYPES),
        "subjects": string_list(raw.get("subjects", []), f"{path}.subjects"),
        "location": _optional_text(raw, "location", path),
        "time_of_day": _optional_text(raw, "time_of_day", path),
        "screen_direction": choice(raw["screen_direction"], f"{path}.screen_direction", DIRECTIONS) if "screen_direction" in raw else "",
        "continuity_group": _optional_text(raw, "continuity_group", path),
        "edit_points": sorted(set(points)),
        "claim_type": choice(raw.get("claim_type", "none"), f"{path}.claim_type", CLAIM_TYPES),
        "protected": boolean(raw["protected"], f"{path}.protected") if "protected" in raw else False,
    }


def validate_asset(raw: Any, index: int) -> dict:
    path = f"b_roll[{index}]"
    raw = _obj(raw, path)
    unknown_keys(raw, ASSET_KEYS, path)
    if "asset_id" not in raw:
        raise EditorialError(f"{path}.asset_id is required")
    aid = text(raw["asset_id"], f"{path}.asset_id", required=True)
    path = f"b_roll[{aid}]"
    for key in ("description", "duration"):
        if key not in raw:
            raise EditorialError(f"{path}.{key} is required")
    duration = num(raw["duration"], f"{path}.duration", exclusive_minimum=0)
    purposes = string_list(raw.get("purpose", []), f"{path}.purpose")
    bad = [p for p in purposes if p not in PURPOSES]
    if bad:
        raise EditorialError(f"{path}.purpose has unsupported value(s): {', '.join(sorted(bad))}")
    defects = string_list(raw.get("defects", []), f"{path}.defects")
    bad = [d for d in defects if d not in DEFECTS]
    if bad:
        raise EditorialError(f"{path}.defects has unsupported value(s): {', '.join(sorted(bad))}")
    u_in = num(raw["usable_in"], f"{path}.usable_in", minimum=0) if "usable_in" in raw else 0.0
    u_out = num(raw["usable_out"], f"{path}.usable_out", exclusive_minimum=0) if "usable_out" in raw else duration
    if u_out > duration + 1e-9:
        raise EditorialError(f"{path}.usable_out must not exceed duration ({duration})")
    if u_out <= u_in:
        raise EditorialError(f"{path}.usable_out must be greater than usable_in")
    s_in = num(raw["source_in"], f"{path}.source_in", minimum=0) if "source_in" in raw else None
    s_out = num(raw["source_out"], f"{path}.source_out", minimum=0) if "source_out" in raw else None
    if (s_in is None) != (s_out is None):
        raise EditorialError(f"{path}.source_in and source_out must be given together")
    if s_in is not None and s_out <= s_in:
        raise EditorialError(f"{path}.source_out must be greater than source_in")
    if (s_in is not None) and "source_file" not in raw:
        raise EditorialError(f"{path}.source_file is required when source_in/source_out are given")
    quality = num(raw["technical_quality"], f"{path}.technical_quality", minimum=0, maximum=1) if "technical_quality" in raw else None
    return {
        "asset_id": aid,
        "description": text(raw["description"], f"{path}.description", required=True).lower(),
        "duration": duration, "usable_in": u_in, "usable_out": u_out, "usable_duration": u_out - u_in,
        "subjects": string_list(raw.get("subjects", []), f"{path}.subjects"),
        "actions": string_list(raw.get("actions", []), f"{path}.actions"),
        "topics": string_list(raw.get("topics", []), f"{path}.topics"),
        "tags": string_list(raw.get("tags", []), f"{path}.tags"),
        "purpose": purposes,
        "location": _optional_text(raw, "location", path),
        "time_of_day": _optional_text(raw, "time_of_day", path),
        "screen_direction": choice(raw["screen_direction"], f"{path}.screen_direction", DIRECTIONS) if "screen_direction" in raw else "",
        "continuity_group": _optional_text(raw, "continuity_group", path),
        "shot_type": choice(raw["shot_type"], f"{path}.shot_type", SHOT_TYPES) if "shot_type" in raw else "",
        "footage_kind": choice(raw["footage_kind"], f"{path}.footage_kind", FOOTAGE_KINDS) if "footage_kind" in raw else None,
        "verified_context": boolean(raw["verified_context"], f"{path}.verified_context") if "verified_context" in raw else None,
        "technical_quality": quality, "defects": defects,
        "rights": choice(raw["rights"], f"{path}.rights", RIGHTS) if "rights" in raw else None,
        "source_file": text(raw["source_file"], f"{path}.source_file", required=True) if "source_file" in raw else "",
        "source_in": s_in, "source_out": s_out,
    }


def validate_synonyms(value: Any) -> list[set[str]]:
    if not isinstance(value, dict):
        raise EditorialError("project.synonyms must be an object of word -> list of words")
    groups = []
    for key, vals in value.items():
        words = string_list(vals, f"project.synonyms.{key}")
        groups.append({key.strip().lower(), *words})
    return groups


def validate_project(payload: Any) -> dict:
    payload = _obj(payload, "project input")
    unknown_keys(payload, TOP_KEYS, "project input")
    for key in ("project", "a_roll", "b_roll"):
        if key not in payload:
            raise EditorialError(f"{key} is required")
    proj = _obj(payload["project"], "project")
    unknown_keys(proj, PROJECT_KEYS, "project")
    title = text(proj.get("title", "Untitled project"), "project.title", required=True)
    target = num(proj["target_duration_seconds"], "project.target_duration_seconds", exclusive_minimum=0) \
        if "target_duration_seconds" in proj else None
    settings = {}
    if "settings" in proj:
        settings = _obj(proj["settings"], "project.settings")
        unknown_keys(settings, PROFILE_KEYS, "project.settings")
    if not isinstance(payload["a_roll"], list):
        raise EditorialError("a_roll must be a list")
    if not isinstance(payload["b_roll"], list):
        raise EditorialError("b_roll must be a list")
    segments, seen = [], set()
    for i, raw in enumerate(payload["a_roll"]):
        seg = validate_segment(raw, i)
        if seg["segment_id"] in seen:
            raise EditorialError(f"duplicate segment_id: {seg['segment_id']}")
        seen.add(seg["segment_id"])
        segments.append(seg)
    segments.sort(key=lambda s: (s["start"], s["end"], s["segment_id"]))
    for a, b in zip(segments, segments[1:]):
        if b["start"] < a["end"] - 1e-9:
            raise EditorialError(f"a_roll segments {a['segment_id']} and {b['segment_id']} overlap on the timeline")
    assets, seen = [], set()
    for i, raw in enumerate(payload["b_roll"]):
        asset = validate_asset(raw, i)
        if asset["asset_id"] in seen:
            raise EditorialError(f"duplicate asset_id: {asset['asset_id']}")
        seen.add(asset["asset_id"])
        assets.append(asset)
    return {
        "title": title,
        "profile": text(proj.get("profile", "default"), "project.profile", required=True).lower(),
        "target_duration_seconds": target, "settings": settings,
        "synonyms": validate_synonyms(proj["synonyms"]) if "synonyms" in proj else [],
        "segments": segments, "assets": assets,
    }

