"""Combine the rule values into one 0-100 continuity risk per cut.

Risk answers: how likely is this cut to read as a continuity error rather than a
clean edit? Components that cannot be measured are ``None`` and are left out of the
weighted mean instead of being counted as zero; coverage reports how much was known.
"""
from __future__ import annotations

from typing import Any

from . import rules

COMPONENTS = ("axis", "screen_direction", "eyeline", "action_match", "angle_size_rule",
              "position", "props", "wardrobe", "lighting", "sound", "time_of_day")

# How each editorial intent re-weights the components (1.0 = unchanged).
INTENT_SCALE: dict[str, dict[str, float]] = {
    "dialogue": {},
    "action": {"screen_direction": 1.5, "action_match": 1.5, "eyeline": 0.5, "props": 0.5},
    "montage": {"axis": 0.4, "screen_direction": 0.6, "eyeline": 0.3, "action_match": 0.3,
                "props": 0.4, "wardrobe": 0.5, "position": 0.3, "time_of_day": 0.2},
}

# What a declared cover does to each component (multiplier on that component).
COVER_EFFECT: dict[str, dict[str, float]] = {
    "neutral_shot": {"axis": 0.10, "screen_direction": 0.10},
    "camera_move": {"axis": 0.10, "screen_direction": 0.10, "angle_size_rule": 0.30},
    "cutaway": {"axis": 0.30, "screen_direction": 0.30, "action_match": 0.40, "props": 0.50,
                "wardrobe": 0.50, "position": 0.40, "lighting": 0.70, "time_of_day": 0.50},
    "sound_bridge": {"sound": 0.30},
    "time_transition": {"action_match": 0.10, "props": 0.20, "wardrobe": 0.20, "lighting": 0.30,
                        "time_of_day": 0.10, "position": 0.20, "sound": 0.50},
}


def measure_cut(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    """Raw numbers behind the components for the cut a -> b."""
    return {
        "angle_delta": rules.angle_delta(a, b), "size_step": rules.size_step(a, b),
        "action_gap": rules.action_gap(a, b), "tone_delta_db": rules.tone_delta(a, b),
        "lighting_delta": rules.lighting_deltas(a, b),
        "timeline_gap_s": round(b["start"] - a["end"], 6), "screen_shift": None,
    }


def components(a: dict[str, Any], b: dict[str, Any], measures: dict[str, Any],
               profile: dict[str, Any]) -> dict[str, float | None]:
    """All eleven raw components for the cut a -> b."""
    shift, pos_risk = rules.position(a, b, profile)
    measures["screen_shift"] = shift
    props = rules.item_mismatches(a, b, "props")
    wardrobe = rules.item_mismatches(a, b, "wardrobe")
    measures["prop_mismatches"] = props
    measures["wardrobe_mismatches"] = wardrobe
    return {
        "axis": rules.axis(a, b),
        "screen_direction": rules.screen_direction(a, b),
        "eyeline": rules.eyeline(a, b, profile),
        "action_match": rules.action_match(measures["action_gap"], profile),
        "angle_size_rule": rules.angle_size_rule(a, b, profile),
        "position": pos_risk,
        "props": rules.item_risk(props, profile),
        "wardrobe": rules.item_risk(wardrobe, profile),
        "lighting": rules.lighting(measures["lighting_delta"], profile),
        "sound": rules.sound(a, b, measures["tone_delta_db"], profile),
        "time_of_day": rules.time_of_day(a, b),
    }


def apply_cover(raw: dict[str, float | None], covers: list[str]) -> dict[str, float | None]:
    """Scale components by the covers declared on the incoming shot."""
    adjusted = dict(raw)
    for cover in covers:
        for key, factor in COVER_EFFECT.get(cover, {}).items():
            if adjusted.get(key) is not None:
                adjusted[key] = adjusted[key] * factor
    return adjusted


def risk(comps: dict[str, float | None], profile: dict[str, Any], intent: str) -> tuple[float, float]:
    """Return ``(risk 0..100, coverage 0..1)`` from the measurable components."""
    scale = INTENT_SCALE[intent]
    weights = {k: w * scale.get(k, 1.0) for k, w in profile["weights"].items()}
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
