"""Profiles: every threshold that decides a jump-cut verdict lives here or in config/.

The numeric defaults are practitioner heuristics for talking-head material, not
standards and not measured audience responses. Change them through a profile.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .errors import InputError
from .util import num, unknown_keys

WEIGHT_KEYS = ("visual_pop", "audio_edge", "speech_integrity", "pause_rhythm",
               "motion_integrity", "time_gap")

DEFAULT_PROFILE: dict[str, Any] = {
    "name": "talking_head",
    "description": "Single-camera talking head, dialogue tightening.",
    "weights": {"visual_pop": 0.30, "audio_edge": 0.18, "speech_integrity": 0.22,
                "pause_rhythm": 0.12, "motion_integrity": 0.10, "time_gap": 0.08},
    "thresholds": {"clean_below": 25, "treat_at": 45, "reject_at": 75, "style_min_pop": 0.5,
                   "component_treat_at": 0.6},
    "visual": {"min_scale_change": 0.15, "pop_saturation": 0.06, "static_floor": 0.25,
               "reframe_effectiveness": 0.85, "angle_rule_deg": 30, "max_subject_height": 1.0},
    "audio": {"level_tolerance_db": 3, "level_saturation_db": 15, "tone_tolerance_db": 3,
              "tone_saturation_db": 12, "crossfade_ms": 10, "mismatch_crossfade_ms": 80,
              "bridge_lead_ms": 150},
    "pause": {"min_s": 0.12, "target_s": 0.25, "max_s": 0.6},
    "gap": {"saturation_s": 8, "cutaway_s": 3},
    "cadence": {"min_segment_s": 0.6, "max_same_framing_run": 3, "max_alternation_run": 4,
                "metronome_cv": 0.15, "max_cuts_per_minute": 30},
    "punch_in_steps": [1.10, 1.15, 1.20, 1.25],
}

# (low, high) bounds for every numeric profile field, addressed as "section.key".
_BOUNDS: dict[str, tuple[float, float]] = {
    "thresholds.clean_below": (0, 100), "thresholds.treat_at": (0, 100),
    "thresholds.reject_at": (0, 100), "thresholds.style_min_pop": (0, 1),
    "thresholds.component_treat_at": (0.05, 1),
    "visual.min_scale_change": (0.01, 2), "visual.pop_saturation": (0.001, 1),
    "visual.static_floor": (0, 1), "visual.reframe_effectiveness": (0, 1),
    "visual.angle_rule_deg": (1, 180), "visual.max_subject_height": (0.1, 2),
    "audio.level_tolerance_db": (0, 60), "audio.level_saturation_db": (0.1, 120),
    "audio.tone_tolerance_db": (0, 60), "audio.tone_saturation_db": (0.1, 120),
    "audio.crossfade_ms": (1, 2000), "audio.mismatch_crossfade_ms": (1, 2000),
    "audio.bridge_lead_ms": (0, 2000),
    "pause.min_s": (0, 5), "pause.target_s": (0, 5), "pause.max_s": (0, 10),
    "gap.saturation_s": (0.1, 3600), "gap.cutaway_s": (0, 3600),
    "cadence.min_segment_s": (0, 60), "cadence.max_same_framing_run": (1, 100),
    "cadence.max_alternation_run": (2, 100), "cadence.metronome_cv": (0, 5),
    "cadence.max_cuts_per_minute": (1, 600),
}
_TEXT_KEYS = {"name", "description"}
_SECTIONS = {key.split(".")[0] for key in _BOUNDS}


def default_profile() -> dict[str, Any]:
    """Return an independent copy of the built-in profile."""
    return copy.deepcopy(DEFAULT_PROFILE)


def validate_profile(profile: Any) -> dict[str, Any]:
    """Merge ``profile`` over the defaults and validate every field."""
    if profile is None:
        return default_profile()
    if not isinstance(profile, dict):
        raise InputError("profile must be an object")
    unknown_keys(profile, _TEXT_KEYS | _SECTIONS | {"weights", "punch_in_steps"}, "profile")
    merged = default_profile()
    for key, value in profile.items():
        if key in _TEXT_KEYS:
            if not isinstance(value, str) or not value.strip():
                raise InputError(f"profile.{key} must be non-empty text")
            merged[key] = value
        elif key == "weights":
            if not isinstance(value, dict) or set(value) != set(WEIGHT_KEYS):
                raise InputError("profile.weights must define exactly: " + ", ".join(WEIGHT_KEYS))
            merged["weights"] = {k: num(v, f"weights.{k}", 0) for k, v in value.items()}
        elif key == "punch_in_steps":
            merged["punch_in_steps"] = _steps(value)
        else:
            if not isinstance(value, dict):
                raise InputError(f"profile.{key} must be an object")
            unknown_keys(value, {k.split(".")[1] for k in _BOUNDS if k.startswith(key + ".")},
                         f"profile.{key}")
            merged[key].update(value)
    if sum(merged["weights"].values()) <= 0:
        raise InputError("profile.weights must sum to more than 0")
    for path, (lo, hi) in _BOUNDS.items():
        section, key = path.split(".")
        merged[section][key] = num(merged[section][key], path, lo, hi)
    t = merged["thresholds"]
    if not t["clean_below"] < t["treat_at"] < t["reject_at"]:
        raise InputError("thresholds must satisfy clean_below < treat_at < reject_at")
    p = merged["pause"]
    if not p["min_s"] <= p["target_s"] <= p["max_s"]:
        raise InputError("pause must satisfy min_s <= target_s <= max_s")
    return merged


def _steps(value: Any) -> list[float]:
    if not isinstance(value, list) or not 1 <= len(value) <= 12:
        raise InputError("punch_in_steps must be a list of 1 to 12 factors")
    steps = [num(v, "punch_in_steps[]", 1.0, 4.0, exclusive_lo=True) for v in value]
    if steps != sorted(steps):
        raise InputError("punch_in_steps must be in ascending order")
    return steps


def load_profile(path: str | Path, name: str) -> dict[str, Any]:
    """Load ``name`` from a profile catalogue JSON file."""
    try:
        config = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InputError(f"cannot read profile configuration: {exc}") from exc
    profiles = config.get("profiles") if isinstance(config, dict) else None
    if not isinstance(profiles, dict) or name not in profiles:
        raise InputError(f"profile {name!r} not found in configuration")
    entry = dict(profiles[name])
    entry["name"] = name
    return validate_profile(entry)
