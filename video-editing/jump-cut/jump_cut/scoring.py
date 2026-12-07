"""Risk components for one cut and their weighted combination.

Risk answers one question: how likely is this cut to read as an unintended glitch
rather than a clean edit? 0 is clean, 100 is a cut that will draw attention for the
wrong reason. Components that cannot be measured are ``None`` and are left out of
the weighted mean instead of being counted as zero.
"""
from __future__ import annotations

from typing import Any

from . import audio, geometry
from .util import clamp01

# How each editorial intent re-weights the components (1.0 = unchanged).
INTENT_SCALE: dict[str, dict[str, float]] = {
    "tighten": {},
    "time_compress": {"time_gap": 0.3, "pause_rhythm": 0.5},
    "stylistic": {"time_gap": 0.3, "pause_rhythm": 0.3, "visual_pop": 0.0},
}

# What a declared cover does to each component (multiplier on that component).
COVER_EFFECT: dict[str, dict[str, float]] = {
    "cutaway": {"visual_pop": 0.10, "motion_integrity": 0.20},
    "overlay": {"visual_pop": 0.10, "motion_integrity": 0.20},
    "transition": {"visual_pop": 0.40},
    "audio_bridge": {"audio_edge": 0.50, "speech_integrity": 0.60},
    "punch_in": {},
}


def visual_pop(measures: dict[str, Any], profile: dict[str, Any]) -> float | None:
    """How visibly the picture jumps. None when subject or camera data is missing."""
    v = profile["visual"]
    scale = measures["scale_change"]
    if measures["same_setup"] is False:
        angle = measures["angle_delta"]
        if angle is None:
            return None
        shortfall = clamp01((v["angle_rule_deg"] - angle) / v["angle_rule_deg"])
        relief = clamp01((scale or 0.0) / v["min_scale_change"]) * v["reframe_effectiveness"]
        return clamp01(shortfall * (1.0 - relief))
    shift = measures["displacement"]
    if shift is None or scale is None:
        return None
    base = max(clamp01(shift / v["pop_saturation"]), v["static_floor"])
    relief = clamp01(scale / v["min_scale_change"]) * v["reframe_effectiveness"]
    return clamp01(base * (1.0 - relief))


def motion_integrity(a: dict[str, Any], b: dict[str, Any], shift: float | None) -> float | None:
    """Cutting while the subject moves cannot hide a pop behind a settled frame."""
    tail = a.get("motion", {}).get("tail")
    head = b.get("motion", {}).get("head")
    if tail is None or head is None:
        return None
    moving = (tail == "moving") + (head == "moving")
    if moving == 0:
        return 0.10
    if moving == 1:
        return 0.50
    return 0.60 if shift is None or shift > 0.02 else 0.30


def time_gap_risk(removed: float | None, profile: dict[str, Any]) -> float | None:
    """Longer skipped time makes a continuity break more likely to be noticed."""
    if removed is None:
        return None
    return clamp01(max(removed, 0.0) / profile["gap"]["saturation_s"])


def components(a: dict[str, Any], b: dict[str, Any], measures: dict[str, Any],
               profile: dict[str, Any], intent: str) -> dict[str, float | None]:
    """All six raw components for the cut a -> b."""
    tail, head = audio.edge_pair(a, b)
    return {
        "visual_pop": visual_pop(measures, profile),
        "audio_edge": audio.edge_mismatch(tail, head, profile),
        "speech_integrity": audio.speech_risk(tail, head),
        "pause_rhythm": audio.pause_risk(measures["pause_total_s"], profile, intent),
        "motion_integrity": motion_integrity(a, b, measures["displacement"]),
        "time_gap": time_gap_risk(measures["removed_s"], profile),
    }


def apply_cover(raw: dict[str, float | None], covers: list[str]) -> dict[str, float | None]:
    """Scale components by the covers declared before the incoming segment."""
    adjusted = dict(raw)
    for cover in covers:
        for key, factor in COVER_EFFECT.get(cover, {}).items():
            if adjusted.get(key) is not None:
                adjusted[key] = adjusted[key] * factor
    return adjusted


def risk(comps: dict[str, float | None], profile: dict[str, Any],
         intent: str) -> tuple[float, float]:
    """Return ``(risk 0..100, coverage 0..1)`` from the measurable components.

    Coverage is the share of total weight that had data; it feeds the confidence value.
    """
    scale = INTENT_SCALE[intent]
    weights = {k: w * scale.get(k, 1.0) for k, w in profile["weights"].items()}
    total = sum(weights.values())
    known = {k: w for k, w in weights.items() if comps.get(k) is not None and w > 0}
    known_weight = sum(known.values())
    if known_weight <= 0:
        return 0.0, 0.0
    score = 100.0 * sum(comps[k] * w for k, w in known.items()) / known_weight
    return round(score, 2), round(known_weight / total, 3) if total > 0 else 0.0


TRIGGER_COMPONENTS = ("visual_pop", "audio_edge", "speech_integrity", "pause_rhythm",
                      "motion_integrity")


def triggered(comps: dict[str, float | None], profile: dict[str, Any], intent: str) -> list[str]:
    """Components serious enough on their own to need treatment, whatever the average says.

    A weighted mean lets one audible or visible problem hide behind several clean
    components, so any single component at or above ``component_treat_at`` counts.
    ``time_gap`` only informs and never triggers; components whose weight the intent
    sets to zero are ignored.
    """
    limit = profile["thresholds"]["component_treat_at"]
    scale = INTENT_SCALE[intent]
    return [k for k in TRIGGER_COMPONENTS
            if comps.get(k) is not None and comps[k] >= limit and scale.get(k, 1.0) > 0]


def measure_cut(a: dict[str, Any], b: dict[str, Any], frame: dict[str, float]) -> dict[str, Any]:
    """Raw geometry and audio numbers for the cut a -> b."""
    tail, head = audio.edge_pair(a, b)
    return {
        "same_setup": geometry.same_setup(a, b),
        "displacement": geometry.displacement(a, b, frame["width"] / frame["height"]),
        "scale_change": geometry.scale_change(a, b),
        "angle_delta": geometry.angle_delta(a, b),
        "removed_s": geometry.source_gap(a, b),
        "pause_total_s": audio.total_pause(tail, head),
        "level_delta_db": audio.level_delta(tail, head),
        "tone_delta_db": audio.tone_delta(tail, head),
        "timeline_gap_s": round(b["start"] - a["end"], 6),
    }
