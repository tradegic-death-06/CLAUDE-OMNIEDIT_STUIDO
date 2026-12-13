"""Profiles: every threshold that decides a multicam verdict lives here or in config/.

The numeric defaults are practitioner heuristics for live-switched and post-switched
multi-camera programmes. The sync limits are rounded from published relative-timing
detectability figures; the rest are not standards. Change them through a profile.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .errors import InputError
from .util import num, unknown_keys

WEIGHT_KEYS = ("sync", "speaker_match", "angle_rule", "axis", "eyeline", "hold", "color",
               "audio", "availability")

DEFAULT_PROFILE: dict[str, Any] = {
    "name": "interview_panel",
    "description": "Interview, panel or two-person conversation covered by fixed cameras.",
    "weights": {"sync": 0.16, "speaker_match": 0.18, "angle_rule": 0.12, "axis": 0.12,
                "eyeline": 0.10, "hold": 0.10, "color": 0.10, "audio": 0.08, "availability": 0.04},
    "thresholds": {"clean_below": 25, "treat_at": 45, "reject_at": 75,
                   "component_treat_at": 0.6, "hard_fail_at": 0.9},
    "sync": {"tolerance_ms": 40, "saturation_ms": 125, "wide_factor": 2.0},
    "sync_defaults": {"timecode": 10, "waveform": 20, "clap": 40, "manual": 80},
    "speaker": {"reaction_s": 2.5, "declared_reaction_s": 6.0, "saturation_s": 8.0,
                "lag_tolerance_s": 0.5, "min_speech_s": 1.0},
    "angle": {"angle_rule_deg": 30},
    "hold": {"min_hold_s": 1.5, "saturation_ratio": 0.34, "max_hold_s": 30.0},
    "color": {"temp_tolerance_k": 150, "temp_saturation_k": 800, "ev_tolerance": 0.3,
              "ev_saturation": 1.0},
    "audio": {"source_mismatch": 0.7, "tone_tolerance_db": 2, "tone_saturation_db": 10,
              "crossfade_ms": 120, "long_crossfade_ms": 400},
    "availability": {"saturation_s": 0.5},
    "program": {"unstable_cut_share": 0.3, "max_angle_share": 0.6, "ping_pong_min_cuts": 4,
                "ping_pong_hold_s": 2.0, "wide_reset_s": 90.0},
}

# (low, high) bounds for every numeric profile field, addressed as "section.key".
_BOUNDS: dict[str, tuple[float, float]] = {
    "thresholds.clean_below": (0, 100), "thresholds.treat_at": (0, 100),
    "thresholds.reject_at": (0, 100), "thresholds.component_treat_at": (0.05, 1),
    "thresholds.hard_fail_at": (0.5, 1),
    "sync.tolerance_ms": (0, 2000), "sync.saturation_ms": (1, 5000), "sync.wide_factor": (1, 10),
    "sync_defaults.timecode": (0, 5000), "sync_defaults.waveform": (0, 5000),
    "sync_defaults.clap": (0, 5000), "sync_defaults.manual": (0, 5000),
    "speaker.reaction_s": (0, 60), "speaker.declared_reaction_s": (0, 120),
    "speaker.saturation_s": (0.1, 600), "speaker.lag_tolerance_s": (0, 30),
    "speaker.min_speech_s": (0, 60),
    "angle.angle_rule_deg": (1, 180),
    "hold.min_hold_s": (0.05, 120), "hold.saturation_ratio": (0.05, 0.95),
    "hold.max_hold_s": (0.5, 3600),
    "color.temp_tolerance_k": (0, 10000), "color.temp_saturation_k": (1, 20000),
    "color.ev_tolerance": (0, 10), "color.ev_saturation": (0.1, 20),
    "audio.source_mismatch": (0, 1), "audio.tone_tolerance_db": (0, 60),
    "audio.tone_saturation_db": (0.1, 120), "audio.crossfade_ms": (1, 5000),
    "audio.long_crossfade_ms": (1, 5000),
    "availability.saturation_s": (0.04, 60),
    "program.unstable_cut_share": (0, 1), "program.max_angle_share": (0.1, 1),
    "program.ping_pong_min_cuts": (3, 1000), "program.ping_pong_hold_s": (0.1, 60),
    "program.wide_reset_s": (1, 36000),
}
_TEXT_KEYS = {"name", "description"}
_SECTIONS = {key.split(".")[0] for key in _BOUNDS}
# (smaller, larger) pairs where the first must not exceed the second.
_ORDERED = (("sync.tolerance_ms", "sync.saturation_ms"),
            ("speaker.reaction_s", "speaker.declared_reaction_s"),
            ("speaker.declared_reaction_s", "speaker.saturation_s"),
            ("color.temp_tolerance_k", "color.temp_saturation_k"),
            ("color.ev_tolerance", "color.ev_saturation"),
            ("audio.tone_tolerance_db", "audio.tone_saturation_db"),
            ("audio.crossfade_ms", "audio.long_crossfade_ms"),
            ("hold.min_hold_s", "hold.max_hold_s"))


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
