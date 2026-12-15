"""Profiles: weights and thresholds. All values are uncalibrated working defaults."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .errors import InputError
from .validation import num

COMPONENTS = ("tonal", "audio", "visual", "pacing", "emotion", "narrative")
WEIGHT_KEYS = set(COMPONENTS)
KEYS = {"weights", "smash_cut_threshold", "timing_offsets", "name", "description", "moderate_ratio", "min_setup_seconds",
        "min_payoff_seconds", "loudness_shock_lu", "max_strong_per_minute", "min_strong_gap_seconds"}

_BASE = {"smash_cut_threshold": 55, "moderate_ratio": 0.65, "min_setup_seconds": 1.5, "min_payoff_seconds": 0.5,
         "loudness_shock_lu": 12, "max_strong_per_minute": 2, "min_strong_gap_seconds": 8,
         "weights": {"tonal": .18, "audio": .18, "visual": .16, "pacing": .14, "emotion": .18, "narrative": .16},
         "timing_offsets": [-.5, -.25, 0, .25, .5]}
DEFAULT_PROFILE = copy.deepcopy(_BASE)
PROFILES: dict[str, dict] = {
    "balanced": {**copy.deepcopy(_BASE), "description": "Evenly balanced editorial contrast."},
    "comedy": {**copy.deepcopy(_BASE), "description": "Prioritises emotional reversal, tonal change, and narrative setup/payoff.",
               "smash_cut_threshold": 48, "min_setup_seconds": 1.0, "min_payoff_seconds": 0.4, "loudness_shock_lu": 15,
               "max_strong_per_minute": 4, "min_strong_gap_seconds": 5,
               "weights": {"tonal": .20, "audio": .12, "visual": .12, "pacing": .12, "emotion": .24, "narrative": .20}},
    "drama": {**copy.deepcopy(_BASE), "description": "Prioritises tonal, emotional, and narrative shifts.",
              "smash_cut_threshold": 58, "min_setup_seconds": 2.5, "min_payoff_seconds": 0.8, "loudness_shock_lu": 10,
              "max_strong_per_minute": 1.5, "min_strong_gap_seconds": 15,
              "weights": {"tonal": .20, "audio": .18, "visual": .12, "pacing": .10, "emotion": .20, "narrative": .20}},
    "trailer": {**copy.deepcopy(_BASE), "description": "Prioritises sonic, visual, and rhythmic impact.",
                "smash_cut_threshold": 52, "min_setup_seconds": 1.0, "min_payoff_seconds": 0.3, "loudness_shock_lu": 18,
                "max_strong_per_minute": 6, "min_strong_gap_seconds": 3,
                "weights": {"tonal": .12, "audio": .24, "visual": .18, "pacing": .20, "emotion": .14, "narrative": .12}},
}


def validate_profile(profile: Any) -> dict:
    if profile is None:
        return copy.deepcopy(DEFAULT_PROFILE)
    if not isinstance(profile, dict):
        raise InputError("profile must be an object")
    unknown = set(profile) - KEYS
    if unknown:
        raise InputError("unknown profile keys: " + ", ".join(sorted(unknown)))
    p = {**copy.deepcopy(DEFAULT_PROFILE), **profile}
    weights = p["weights"]
    if not isinstance(weights, dict) or set(weights) != WEIGHT_KEYS:
        raise InputError("weights must define exactly: " + ", ".join(sorted(WEIGHT_KEYS)))
    clean = {k: num(v, "weights." + k, 0) for k, v in weights.items()}
    if sum(clean.values()) <= 0:
        raise InputError("weights must sum to > 0")
    p["weights"] = clean
    p["smash_cut_threshold"] = num(p["smash_cut_threshold"], "smash_cut_threshold", 0, 100)
    p["moderate_ratio"] = num(p["moderate_ratio"], "moderate_ratio", 0, 1)
    for key, hi in (("min_setup_seconds", 60), ("min_payoff_seconds", 60), ("loudness_shock_lu", 60),
                    ("max_strong_per_minute", 600), ("min_strong_gap_seconds", 3600)):
        p[key] = num(p[key], key, 0, hi)
    offsets = p["timing_offsets"]
    if not isinstance(offsets, list) or not offsets or len(offsets) > 31:
        raise InputError("timing_offsets must be a non-empty list of at most 31 numbers")
    p["timing_offsets"] = [num(x, "timing_offsets[]", -10, 10) for x in offsets]
    for key in ("name", "description"):
        if key in p and not isinstance(p[key], str):
            raise InputError(f"{key} must be text")
    return p


def builtin(name: str) -> dict:
    if name not in PROFILES:
        raise InputError(f"unknown profile {name!r} (available: {', '.join(sorted(PROFILES))})")
    p = validate_profile(PROFILES[name])
    p["name"] = name
    return p


def load_profile(path: Any, name: str) -> dict:
    try:
        config = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InputError(f"cannot read profile configuration: {exc}") from exc
    profiles = config.get("profiles") if isinstance(config, dict) else None
    if not isinstance(profiles, dict) or name not in profiles:
        raise InputError(f"profile {name!r} not found in configuration")
    p = dict(profiles[name])
    p["name"] = name
    return validate_profile(p)
