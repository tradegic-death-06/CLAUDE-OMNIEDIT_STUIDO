"""Editorial profiles: weights, thresholds and hold ranges.

All numbers here are working-practice defaults, not standards. They rank candidates
for human review and should be calibrated against the editor's own choices
(see references/calibration.md).
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .errors import EditorialError
from .util import integer, num, unknown_keys

COMPONENTS = ("relevance", "purpose_fit", "continuity", "provenance", "variety", "hold_fit", "technical")

_NUMERIC = {
    "minimum_score": (0, 100), "strong_score": (0, 100), "coverage_threshold": (0, 100),
    "hold_min": (0.2, 30), "hold_max": (0.2, 60), "edit_lead": (0, 5), "edit_tail": (0, 5),
    "max_cover_ratio": (0.05, 1.0), "reuse_gap_seconds": (0, 3600),
    "max_uncovered_seconds": (1, 600), "critical_floor": (0, 1), "min_insert_gap": (0, 30),
}
PROFILE_KEYS = set(_NUMERIC) | {"weights", "critical", "max_candidates"}

_BASE = {
    "minimum_score": 50, "strong_score": 75, "coverage_threshold": 60, "max_candidates": 3,
    "hold_min": 2.0, "hold_max": 5.0, "edit_lead": 0.4, "edit_tail": 0.6,
    "max_cover_ratio": 0.6, "reuse_gap_seconds": 30, "max_uncovered_seconds": 20,
    "critical_floor": 0.25, "min_insert_gap": 1.0, "critical": ["relevance", "hold_fit"],
    "weights": {"relevance": .30, "purpose_fit": .18, "continuity": .12, "provenance": .12,
                "variety": .10, "hold_fit": .10, "technical": .08},
}


def _make(**over: Any) -> dict:
    p = copy.deepcopy(_BASE)
    for k, v in over.items():
        p[k] = v
    return p


DEFAULT_PROFILES: dict[str, dict] = {
    "default": _make(),
    "documentary": _make(minimum_score=55, coverage_threshold=65, hold_min=2.5, hold_max=6.5,
                         edit_lead=0.5, edit_tail=0.8, max_cover_ratio=0.65, max_uncovered_seconds=25,
                         weights={"relevance": .30, "purpose_fit": .14, "continuity": .14, "provenance": .18,
                                  "variety": .06, "hold_fit": .10, "technical": .08}),
    "interview": _make(hold_min=2.0, hold_max=5.0, max_cover_ratio=0.45, max_uncovered_seconds=45,
                       weights={"relevance": .30, "purpose_fit": .18, "continuity": .16, "provenance": .10,
                                "variety": .08, "hold_fit": .10, "technical": .08}),
    "cinematic": _make(hold_min=3.0, hold_max=8.0, edit_lead=0.6, edit_tail=1.0, max_cover_ratio=0.5,
                       max_uncovered_seconds=40,
                       weights={"relevance": .24, "purpose_fit": .16, "continuity": .18, "provenance": .08,
                                "variety": .14, "hold_fit": .12, "technical": .08}),
    "commercial": _make(minimum_score=55, hold_min=1.2, hold_max=4.0, edit_lead=0.3, edit_tail=0.4,
                        max_cover_ratio=0.8, max_uncovered_seconds=8, reuse_gap_seconds=20,
                        weights={"relevance": .28, "purpose_fit": .20, "continuity": .10, "provenance": .10,
                                 "variety": .08, "hold_fit": .10, "technical": .14}),
    "fast_paced": _make(hold_min=0.8, hold_max=3.0, edit_lead=0.25, edit_tail=0.35, max_cover_ratio=0.85,
                        max_uncovered_seconds=6, reuse_gap_seconds=15,
                        weights={"relevance": .26, "purpose_fit": .18, "continuity": .08, "provenance": .08,
                                 "variety": .16, "hold_fit": .16, "technical": .08}),
}


def validate_profile(profile: Any, name: str) -> dict:
    path = f"profile '{name}'"
    if not isinstance(profile, dict):
        raise EditorialError(f"{path} must be an object")
    unknown_keys(profile, PROFILE_KEYS, path)
    out = copy.deepcopy(_BASE)
    for key, (lo, hi) in _NUMERIC.items():
        if key in profile:
            out[key] = num(profile[key], f"{path}.{key}", minimum=lo, maximum=hi)
    if "max_candidates" in profile:
        out["max_candidates"] = integer(profile["max_candidates"], f"{path}.max_candidates", minimum=1, maximum=10)
    if "weights" in profile:
        w = profile["weights"]
        if not isinstance(w, dict) or set(w) != set(COMPONENTS):
            raise EditorialError(f"{path}.weights must define exactly the {len(COMPONENTS)} components: "
                                 + ", ".join(COMPONENTS))
        out["weights"] = {k: num(w[k], f"{path}.weights.{k}", minimum=0, maximum=1) for k in COMPONENTS}
    if abs(sum(out["weights"].values()) - 1.0) > 1e-6:
        raise EditorialError(f"{path}.weights must sum to 1.0")
    if "critical" in profile:
        crit = profile["critical"]
        if not isinstance(crit, list) or any(c not in COMPONENTS for c in crit):
            raise EditorialError(f"{path}.critical must list component names from: " + ", ".join(COMPONENTS))
        out["critical"] = list(dict.fromkeys(crit))
    if out["hold_min"] > out["hold_max"]:
        raise EditorialError(f"{path}.hold_min must not exceed hold_max")
    if out["minimum_score"] > out["strong_score"]:
        raise EditorialError(f"{path}.minimum_score must not exceed strong_score")
    out["name"] = name
    return out


def load_profiles(path: str | Path | None = None) -> dict[str, dict]:
    """Return validated profiles. With a path, the JSON file's profiles replace the built-ins."""
    if path is None:
        return {n: validate_profile(p, n) for n, p in DEFAULT_PROFILES.items()}
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise EditorialError(f"cannot read profile file: {exc}") from exc
    return profiles_from_data(data)


def profiles_from_data(data: Any) -> dict[str, dict]:
    if not isinstance(data, dict) or not isinstance(data.get("profiles"), dict) or not data["profiles"]:
        raise EditorialError("profile file must be an object with a non-empty 'profiles' object")
    unknown_keys(data, {"profiles", "schema_version"}, "profile file")
    return {n: validate_profile(p, n) for n, p in data["profiles"].items()}


def apply_settings(profile: dict, settings: dict) -> dict:
    """Overlay project-level overrides (validated like a profile)."""
    merged = {**profile, **settings}
    if "weights" in settings:
        merged["weights"] = settings["weights"]
    return validate_profile({k: v for k, v in merged.items() if k != "name"}, profile["name"])
