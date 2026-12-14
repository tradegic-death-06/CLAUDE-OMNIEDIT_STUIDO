"""Scoring settings: thresholds and weighted profiles, validated before use."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

DIMS = ("graphic", "composition", "action", "subject", "eyeline", "colour", "direction", "conceptual", "audio")

DEFAULT_SETTINGS: dict[str, Any] = {
    "version": "2.0",
    "defaults": {"minimum_confidence": 0.35, "weak_threshold": 0.45, "strong_threshold": 0.78,
                 "numeric_tolerance": 0.35, "critical_floor": 0.3, "strong_dimension": 0.75,
                 "minimum_outgoing_s": 1.0},
    "profiles": {
        "balanced": {"weights": {"graphic": 1, "composition": 1.2, "action": 1.2, "subject": 1, "eyeline": 0.8,
                                 "colour": 0.7, "direction": 0.9, "conceptual": 0.8, "audio": 0.6},
                     "critical": []},
        "strict_continuity": {"weights": {"graphic": 0.8, "composition": 1.1, "action": 1.5, "subject": 1.2,
                                          "eyeline": 1.4, "colour": 0.4, "direction": 1.5, "conceptual": 0.2,
                                          "audio": 0.5},
                              "critical": ["action", "direction", "eyeline"]},
        "expressive_match": {"weights": {"graphic": 1.3, "composition": 1.3, "action": 0.8, "subject": 0.6,
                                         "eyeline": 0.5, "colour": 1.1, "direction": 0.6, "conceptual": 1.5,
                                         "audio": 0.8},
                             "critical": ["graphic"]},
        "audio_led": {"weights": {"graphic": 0.4, "composition": 0.4, "action": 0.5, "subject": 0.6, "eyeline": 0.3,
                                  "colour": 0.3, "direction": 0.4, "conceptual": 0.8, "audio": 2},
                      "critical": ["audio"]},
    },
}


def _num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def resolve_settings(settings: dict[str, Any] | None) -> dict[str, Any]:
    """Merge ``settings`` over the built-in defaults and validate the result (``ValueError`` on problems)."""
    merged = copy.deepcopy(DEFAULT_SETTINGS)
    if settings is not None:
        if not isinstance(settings, dict):
            raise ValueError("settings must be an object")
        extra = set(settings) - {"version", "defaults", "profiles"}
        if extra:
            raise ValueError("unknown settings keys: " + ", ".join(sorted(extra)))
        merged["defaults"].update(settings.get("defaults", {}))
        if "profiles" in settings:
            if not isinstance(settings["profiles"], dict):
                raise ValueError("profiles must be an object")
            merged["profiles"] = {**merged["profiles"], **settings["profiles"]}
    d = merged["defaults"]
    for key, value in d.items():
        if key not in DEFAULT_SETTINGS["defaults"]:
            raise ValueError(f"unknown default: {key}")
        if not _num(value) or value < 0:
            raise ValueError(f"default {key} must be a non-negative number")
    for key in ("minimum_confidence", "weak_threshold", "strong_threshold", "numeric_tolerance", "critical_floor",
                "strong_dimension"):
        if not 0 <= d[key] <= 1:
            raise ValueError(f"default {key} must be between 0 and 1")
    if d["weak_threshold"] >= d["strong_threshold"]:
        raise ValueError("weak_threshold must be below strong_threshold")
    for name, profile in merged["profiles"].items():
        if not isinstance(profile, dict) or set(profile) - {"weights", "critical"}:
            raise ValueError(f"profile {name}: only weights and critical are allowed")
        weights = profile.get("weights")
        if not isinstance(weights, dict) or not weights or any(k not in DIMS or not _num(v) or v < 0
                                                              for k, v in weights.items()) \
                or sum(weights.values()) <= 0:
            raise ValueError("invalid profile weights")
        critical = profile.get("critical", [])
        if not isinstance(critical, list) or any(c not in DIMS for c in critical):
            raise ValueError(f"profile {name}: critical must list known dimensions")
        profile["critical"] = list(critical)
    return merged


def load_settings(path: str | Path) -> dict[str, Any]:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read settings: {exc}") from exc
