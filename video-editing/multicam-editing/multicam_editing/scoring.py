"""Combine the rule values into one 0-100 risk per cut.

Risk answers: how likely is this angle switch to look or sound wrong to a viewer?
Components that cannot be measured are ``None`` and are left out of the weighted mean
instead of being counted as zero; components that do not apply to the pair of angles
are left out of both the mean and the coverage figure.
"""
from __future__ import annotations

from typing import Any

from . import rules

COMPONENTS = ("sync", "speaker_match", "angle_rule", "axis", "eyeline", "hold", "color",
              "audio", "availability")

# How each editorial intent re-weights the components (1.0 = unchanged).
INTENT_SCALE: dict[str, dict[str, float]] = {
    "conversation": {},
    "performance": {"speaker_match": 0.3, "eyeline": 0.3, "axis": 0.6, "angle_rule": 0.6,
                    "hold": 0.5, "sync": 1.3, "audio": 1.2},
    "presentation": {"speaker_match": 1.2, "eyeline": 0.3, "axis": 0.5, "angle_rule": 0.8,
                     "hold": 1.2, "color": 1.2},
}

# What a declared cover does to each component (multiplier on that component).
COVER_EFFECT: dict[str, dict[str, float]] = {
    "sync_checked": {"sync": 0.30},
    "audio_bridge": {"audio": 0.30},
    "graded": {"color": 0.30},
    "cutaway": {"axis": 0.30, "angle_rule": 0.40, "eyeline": 0.50},
    "reaction": {},
}


def components(a_seg: dict[str, Any], b_seg: dict[str, Any], angles: dict[str, Any],
               speech: list[dict[str, Any]] | None, profile: dict[str, Any],
               fps: float) -> tuple[dict[str, float | None], list[str], dict[str, Any]]:
    """Return ``(raw components, not-applicable keys, measures)`` for the cut a_seg -> b_seg."""
    a, b = angles[a_seg["angle"]], angles[b_seg["angle"]]
    results = {
        "sync": rules.sync(b_seg, b, profile),
        "speaker_match": rules.speaker_match(b_seg, b, speech, profile),
        "angle_rule": rules.angle_rule(a, b, profile),
        "axis": rules.axis(a, b),
        "eyeline": rules.eyeline(a, b),
        "hold": rules.hold(b_seg, profile),
        "color": rules.color(a, b, profile),
        "audio": rules.audio(a_seg, b_seg, a, b, profile),
        "availability": rules.availability(b_seg, b, profile, fps),
    }
    raw: dict[str, float | None] = {}
    not_applicable: list[str] = []
    measures: dict[str, Any] = {}
    for key in COMPONENTS:
        value, measured = results[key]
        measures.update(measured)
        if value is rules.NA:
            not_applicable.append(key)
            raw[key] = None
        else:
            raw[key] = value
    return raw, not_applicable, measures


def apply_cover(raw: dict[str, float | None], covers: list[str]) -> dict[str, float | None]:
    """Scale components by the covers declared on the incoming segment."""
    adjusted = dict(raw)
    for cover in covers:
        for key, factor in COVER_EFFECT.get(cover, {}).items():
            if adjusted.get(key) is not None:
                adjusted[key] = adjusted[key] * factor
    return adjusted


def risk(comps: dict[str, float | None], not_applicable: list[str], profile: dict[str, Any],
         intent: str) -> tuple[float, float]:
    """Return ``(risk 0..100, coverage 0..1)`` from the measurable components."""
    scale = INTENT_SCALE[intent]
    weights = {k: w * scale.get(k, 1.0) for k, w in profile["weights"].items()
               if k not in not_applicable}
    total = sum(weights.values())
    known = {k: w for k, w in weights.items() if comps.get(k) is not None and w > 0}
    known_weight = sum(known.values())
    if known_weight <= 0 or total <= 0:
        return 0.0, 0.0
    score = 100.0 * sum(comps[k] * w for k, w in known.items()) / known_weight
    return round(score, 2), round(known_weight / total, 3)


def triggered(comps: dict[str, float | None], profile: dict[str, Any], intent: str) -> list[str]:
    """Components serious enough on their own to need treatment, whatever the average says."""
    limit = profile["thresholds"]["component_treat_at"]
    scale = INTENT_SCALE[intent]
    return [k for k in COMPONENTS
            if comps.get(k) is not None and comps[k] >= limit and scale.get(k, 1.0) > 0
            and profile["weights"][k] > 0]
