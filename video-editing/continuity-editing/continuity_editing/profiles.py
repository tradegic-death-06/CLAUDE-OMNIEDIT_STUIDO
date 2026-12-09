"""Profiles: every threshold that decides a continuity verdict lives here or in config/.

The numeric defaults are practitioner heuristics for scripted dialogue coverage, not
standards and not measured audience responses. Change them through a profile.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .errors import InputError
from .util import num, unknown_keys

WEIGHT_KEYS = ("axis", "screen_direction", "eyeline", "action_match", "angle_size_rule",
               "position", "props", "wardrobe", "lighting", "sound", "time_of_day")

DEFAULT_PROFILE: dict[str, Any] = {
    "name": "dialogue_scene",
    "description": "Scripted dialogue coverage: master, two-shots and over-the-shoulder pairs.",
    "weights": {"axis": 0.18, "screen_direction": 0.12, "eyeline": 0.16, "action_match": 0.14,
                "angle_size_rule": 0.08, "position": 0.04, "props": 0.06, "wardrobe": 0.06,
                "lighting": 0.06, "sound": 0.06, "time_of_day": 0.04},
    "thresholds": {"clean_below": 25, "treat_at": 45, "reject_at": 75,
                   "component_treat_at": 0.6, "hard_fail_at": 0.9},
    "rules": {"angle_rule_deg": 30, "position_tolerance": 0.08, "position_saturation": 0.35,
              "eyeline_elev_tolerance_deg": 5, "eyeline_elev_saturation_deg": 25,
              "phase_tolerance": 0.05, "skip_saturation": 0.30, "repeat_saturation": 0.20},
    "items": {"minor_weight": 0.5, "critical_weight": 1.0},
    "lighting": {"temp_tolerance_k": 200, "temp_saturation_k": 1500, "ev_tolerance": 0.3,
                 "ev_saturation": 1.5, "azimuth_tolerance_deg": 15, "azimuth_saturation_deg": 75},
    "sound": {"tone_tolerance_db": 2, "tone_saturation_db": 10, "ambience_mismatch": 1.0,
              "music_mismatch": 0.6, "crossfade_ms": 120, "long_crossfade_ms": 400},
    "sequence": {"unstable_cut_share": 0.3, "max_unresolved_axis_flips": 1,
                 "min_shots_for_establishing": 3},
    "treatment": {"neutral_shot_s": 1.5, "cutaway_s": 1.2, "transition_s": 0.75,
                  "eyeline_y_pct_per_deg": 0.4, "eyeline_y_max_pct": 6},
}

# (low, high) bounds for every numeric profile field, addressed as "section.key".
_BOUNDS: dict[str, tuple[float, float]] = {
    "thresholds.clean_below": (0, 100), "thresholds.treat_at": (0, 100),
    "thresholds.reject_at": (0, 100), "thresholds.component_treat_at": (0.05, 1),
    "thresholds.hard_fail_at": (0.5, 1),
    "rules.angle_rule_deg": (1, 180), "rules.position_tolerance": (0, 1),
    "rules.position_saturation": (0.01, 1), "rules.eyeline_elev_tolerance_deg": (0, 90),
    "rules.eyeline_elev_saturation_deg": (1, 180), "rules.phase_tolerance": (0, 1),
    "rules.skip_saturation": (0.01, 1), "rules.repeat_saturation": (0.01, 1),
    "items.minor_weight": (0, 1), "items.critical_weight": (0, 1),
    "lighting.temp_tolerance_k": (0, 10000), "lighting.temp_saturation_k": (1, 20000),
    "lighting.ev_tolerance": (0, 10), "lighting.ev_saturation": (0.1, 20),
    "lighting.azimuth_tolerance_deg": (0, 180), "lighting.azimuth_saturation_deg": (1, 360),
    "sound.tone_tolerance_db": (0, 60), "sound.tone_saturation_db": (0.1, 120),
    "sound.ambience_mismatch": (0, 1), "sound.music_mismatch": (0, 1),
    "sound.crossfade_ms": (1, 5000), "sound.long_crossfade_ms": (1, 5000),
    "sequence.unstable_cut_share": (0, 1), "sequence.max_unresolved_axis_flips": (0, 1000),
    "sequence.min_shots_for_establishing": (1, 1000),
    "treatment.neutral_shot_s": (0.1, 30), "treatment.cutaway_s": (0.1, 30),
    "treatment.transition_s": (0.05, 30), "treatment.eyeline_y_pct_per_deg": (0, 5),
    "treatment.eyeline_y_max_pct": (0, 50),
}
_TEXT_KEYS = {"name", "description"}
_SECTIONS = {key.split(".")[0] for key in _BOUNDS}
# (smaller, larger) pairs where the first must not exceed the second.
_ORDERED = (("rules.eyeline_elev_tolerance_deg", "rules.eyeline_elev_saturation_deg"),
            ("rules.phase_tolerance", "rules.skip_saturation"),
            ("rules.phase_tolerance", "rules.repeat_saturation"),
            ("rules.position_tolerance", "rules.position_saturation"),
            ("lighting.temp_tolerance_k", "lighting.temp_saturation_k"),
            ("lighting.ev_tolerance", "lighting.ev_saturation"),
            ("lighting.azimuth_tolerance_deg", "lighting.azimuth_saturation_deg"),
            ("sound.tone_tolerance_db", "sound.tone_saturation_db"),
            ("sound.crossfade_ms", "sound.long_crossfade_ms"))


def default_profile() -> dict[str, Any]:
    """Return an independent copy of the built-in profile."""
    return copy.deepcopy(DEFAULT_PROFILE)


def validate_profile(profile: Any) -> dict[str, Any]:
    """Merge ``profile`` over the defaults and validate every field."""
    if profile is None:
        return default_profile()
    if not isinstance(profile, dict):
        raise InputError("profile must be an object")
    unknown_keys(profile, _TEXT_KEYS | _SECTIONS | {"weights"}, "profile")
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
    for small, large in _ORDERED:
        (s1, k1), (s2, k2) = small.split("."), large.split(".")
        if merged[s1][k1] > merged[s2][k2]:
            raise InputError(f"profile {small} must not exceed {large}")
    return merged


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
