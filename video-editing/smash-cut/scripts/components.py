"""Six contrast components. Each returns (value 0..1 or None when nothing was annotated, reasons, detail).

None means "no data": the component is left out of the score and lowers confidence. It is never
counted as "no contrast" and never as agreement.
"""
from __future__ import annotations

import math
from typing import Any

from .vocab import EMOTIONS, IMPACT_FUNCTIONS, SILENCE, scale_index, token_distance

Result = tuple["float | None", "list[str]", "dict[str, Any]"]


def _both(a: dict, b: dict, key: str) -> bool:
    return key in a and key in b


def tonal(a: dict, b: dict) -> Result:
    hits, dists = [], []
    for key in ("mood", "tone", "context"):
        if _both(a, b, key):
            d = token_distance(a[key], b[key])
            dists.append(d)
            if d > 0:
                hits.append(key)
    if not dists:
        return None, [], {"fields": []}
    return round(sum(dists) / len(dists), 4), ["tonal_%s_change" % k for k in hits], {"fields": hits}


def visual(a: dict, b: dict) -> Result:
    signals, hits, reasons = [], [], []
    for key in ("shot_scale", "framing", "colour", "composition", "visual_motif"):
        if not _both(a, b, key):
            continue
        ia, ib = (scale_index(a[key]), scale_index(b[key])) if key == "shot_scale" else (None, None)
        if ia is not None and ib is not None:
            d = min(1.0, abs(ia - ib) / 3)  # three steps on the scale (wide to close-up) is a full jump
        else:
            d = token_distance(a[key], b[key])
        signals.append(d)
        if d > 0:
            hits.append(key)
            reasons.append("visual_%s_change" % key)
    for key, reason in (("brightness", "brightness_discontinuity"), ("visual_density", "visual_density_discontinuity")):
        if _both(a, b, key):
            delta = abs(b[key] - a[key])
            signals.append(min(1.0, delta / 0.6))
            if delta >= (0.35 if key == "brightness" else 0.4):
                reasons.append(reason)
    if not signals:
        return None, [], {"fields": []}
    value = 0.5 * (sum(signals) / len(signals)) + 0.5 * max(signals)
    return round(min(1.0, value), 4), reasons, {"fields": hits}


def audio(a: dict, b: dict, shock_lu: float = 12) -> Result:
    signals, reasons, detail = [], [], {"loudness_delta_db": None, "pause_before": b.get("pause_before")}
    sa, sb = a.get("sound_state"), b.get("sound_state")
    if sa and sb:
        silent_a, silent_b = sa in SILENCE, sb in SILENCE
        if silent_a and not silent_b:
            signals.append(0.85); reasons += ["sound_state_change", "silence_to_sound"]
        elif silent_b and not silent_a:
            signals.append(0.85); reasons += ["sound_state_change", "sound_to_silence"]
        elif silent_a and silent_b:
            signals.append(0.0)
        else:
            d = token_distance(sa, sb)
            signals.append(0.65 * d)
            if d > 0:
                reasons.append("sound_state_change")
    if _both(a, b, "loudness_db"):
        delta = b["loudness_db"] - a["loudness_db"]
        detail["loudness_delta_db"] = round(delta, 2)
        signals.append(min(1.0, abs(delta) / 24))
        if abs(delta) >= shock_lu:
            reasons.append("large_loudness_delta")
    if _both(a, b, "audio_intensity"):
        signals.append(min(1.0, abs(b["audio_intensity"] - a["audio_intensity"]) / 10))
    if _both(a, b, "audio_motif"):
        d = token_distance(a["audio_motif"], b["audio_motif"])
        signals.append(0.5 * d)
        if d > 0:
            reasons.append("audio_motif_change")
    if "pause_before" in b:
        signals.append(min(1.0, b["pause_before"] / 2))
        if b["pause_before"] >= 0.5:
            reasons.append("annotated_pause_before_incoming_shot")
    if not signals:
        return None, [], detail
    return round(max(signals), 4), reasons, detail


def pacing(a: dict, b: dict) -> Result:
    da, db = a["duration"], b["duration"]
    signals = [min(1.0, abs(math.log(db / da)) / math.log(6))]
    detail = {"duration_ratio": round(db / da, 3)}
    if _both(a, b, "energy"):
        signals.append(min(1.0, abs(b["energy"] - a["energy"]) / 10))
    if _both(a, b, "rhythm_rate"):
        signals.append(min(1.0, abs(b["rhythm_rate"] - a["rhythm_rate"]) / 4))
    if _both(a, b, "rhythm_pattern"):
        signals.append(0.5 * token_distance(a["rhythm_pattern"], b["rhythm_pattern"]))
    value = max(signals)
    return round(value, 4), (["strong_pacing_disruption"] if value >= 0.5 else []), detail


def emotion(a: dict, b: dict) -> Result:
    if not _both(a, b, "emotion"):
        return None, [], {}
    (va, aa), (vb, ab) = EMOTIONS[a["emotion"]], EMOTIONS[b["emotion"]]
    distance = math.hypot((vb - va) / 2, ab - aa)
    value = min(1.0, distance / 1.2)
    detail = {"from": a["emotion"], "to": b["emotion"], "valence_shift": round(vb - va, 2), "arousal_shift": round(ab - aa, 2)}
    return round(value, 4), (["emotional_state_change"] if a["emotion"] != b["emotion"] else []), detail


def narrative(a: dict, b: dict) -> Result:
    value, reasons = None, []
    if _both(a, b, "narrative_function"):
        fa, fb = a["narrative_function"], b["narrative_function"]
        if fa == fb:
            value = 0.0
        elif fb in IMPACT_FUNCTIONS and fa not in IMPACT_FUNCTIONS:
            value = 1.0
            reasons.append("narrative_function_change")
        else:
            value = 0.5
            reasons.append("narrative_function_change")
    if _both(a, b, "intended_impact"):
        differs = a["intended_impact"] != b["intended_impact"]
        if differs:
            reasons.append("intended_impact_shift")
        value = max(value or 0.0, 0.5 if differs else 0.0)
    return (None if value is None and not reasons else value), reasons, {}


def evaluate(a: dict, b: dict, profile: dict) -> tuple[dict, list[str], dict]:
    """Return (component values incl. None, reasons, details)."""
    parts, reasons, details = {}, [], {}
    for name, fn in (("tonal", tonal), ("audio", lambda x, y: audio(x, y, profile["loudness_shock_lu"])), ("visual", visual),
                     ("pacing", pacing), ("emotion", emotion), ("narrative", narrative)):
        value, why, detail = fn(a, b)
        parts[name], details[name] = value, detail
        reasons += why
    return parts, sorted(set(reasons)), details
