"""One function per multicam rule. Each returns ``(value, measures)``.

``value`` is a risk from 0 (no problem) to 1 (certain problem), ``None`` when the
annotation needed to judge it is missing, or ``NA`` when the rule does not apply to
this pair of angles. Measures carry the raw numbers behind the value.
"""
from __future__ import annotations

from typing import Any

from .util import clamp01
from .validation import SHOT_SIZES

NA = "not_applicable"
WIDE_SIZES = ("extreme_wide", "wide")
SIZE_INDEX = {name: i for i, name in enumerate(SHOT_SIZES)}

Result = tuple[Any, dict[str, Any]]


def ramp(value: float, free: float, full: float) -> float:
    """0 up to ``free``, 1 from ``full``, linear between."""
    if value <= free:
        return 0.0
    if full <= free or value >= full:
        return 1.0
    return clamp01((value - free) / (full - free))


def sync_error_ms(angle: dict[str, Any], start: float, end: float, profile: dict[str, Any]) -> float | None:
    """Worst-case sync error of ``angle`` across ``start..end`` in milliseconds.

    Uncertainty of the sync method plus linear clock drift measured from the
    reference time, taken at whichever end of the segment is farther from it.
    """
    sync = angle.get("sync")
    if sync is None:
        return None
    uncertainty = sync.get("uncertainty_ms", profile["sync_defaults"][sync["method"]])
    distance = max(abs(start - sync["reference_time_s"]), abs(end - sync["reference_time_s"]))
    return uncertainty + sync["drift_ppm"] * 1e-6 * distance * 1000.0


def sync(seg: dict[str, Any], angle: dict[str, Any], profile: dict[str, Any]) -> Result:
    """Residual audio/picture offset of the incoming angle; lips are hard to read on wides."""
    error = sync_error_ms(angle, seg["start"], seg["end"], profile)
    if error is None:
        return None, {"sync_error_ms": None}
    factor = profile["sync"]["wide_factor"] if angle.get("shot_size") in WIDE_SIZES else 1.0
    value = ramp(error, profile["sync"]["tolerance_ms"] * factor, profile["sync"]["saturation_ms"] * factor)
    return value, {"sync_error_ms": round(error, 2), "sync_tolerance_ms": profile["sync"]["tolerance_ms"] * factor}


def speaker_match(seg: dict[str, Any], angle: dict[str, Any], speech: list[dict[str, Any]] | None,
                  profile: dict[str, Any]) -> Result:
    """Share of speech in the segment, beyond a reaction allowance, where nobody speaking is on screen."""
    if speech is None:
        return None, {"off_speaker_s": None, "speech_s": None}
    off_s, speech_s = speaker_off_time(seg["start"], seg["end"], angle["subjects"], speech)
    p = profile["speaker"]
    allowance = p["declared_reaction_s"] if "reaction" in seg["covers"] else p["reaction_s"]
    value = 1.0 if off_s > allowance and p["saturation_s"] <= allowance \
        else ramp(off_s, allowance, p["saturation_s"])
    return value, {"off_speaker_s": round(off_s, 3), "speech_s": round(speech_s, 3),
                   "reaction_allowance_s": allowance}


def speaker_off_time(start: float, end: float, visible: list[str],
                     speech: list[dict[str, Any]]) -> tuple[float, float]:
    """Seconds of speech in ``start..end`` with no speaker visible, and total seconds of speech.

    Overlapping speakers are handled slice by slice: a slice counts as covered when
    any speaker active in it is on screen.
    """
    clipped = [(max(s["start"], start), min(s["end"], end), s["speaker_id"]) for s in speech
               if s["end"] > start and s["start"] < end]
    points = sorted({start, end, *(p for c in clipped for p in c[:2])})
    off = total = 0.0
    for lo, hi in zip(points, points[1:]):
        active = [who for s, e, who in clipped if s <= lo and e >= hi]
        if not active:
            continue
        total += hi - lo
        if not any(who in visible for who in active):
            off += hi - lo
    return off, total


def angle_rule(a: dict[str, Any], b: dict[str, Any], profile: dict[str, Any]) -> Result:
    """The 30 degree guideline for two cameras on the same subject: close angles read as a jump cut."""
    pa, pb = a.get("primary_subject"), b.get("primary_subject")
    if pa is None or pb is None or pa != pb:
        return NA, {"angle_delta": None, "size_step": None}
    if "camera_angle_deg" not in a or "camera_angle_deg" not in b \
            or "shot_size" not in a or "shot_size" not in b:
        return None, {"angle_delta": None, "size_step": None}
    raw = abs(a["camera_angle_deg"] - b["camera_angle_deg"])
    delta = min(raw, 360 - raw)
    step = abs(SIZE_INDEX[a["shot_size"]] - SIZE_INDEX[b["shot_size"]])
    rule = profile["angle"]["angle_rule_deg"]
    shortfall = clamp01((rule - delta) / rule)
    value = shortfall * {0: 1.0, 1: 0.5}.get(step, 0.0)
    return value, {"angle_delta": round(delta, 2), "size_step": step}


def axis(a: dict[str, Any], b: dict[str, Any]) -> Result:
    """Cameras on opposite sides of the line of action reverse screen direction when intercut."""
    sa, sb = a.get("axis_side"), b.get("axis_side")
    if sa is None or sb is None:
        return None, {}
    if sa == "N" or sb == "N" or sa == sb:
        return 0.0, {"axis_sides": [sa, sb]}
    return 1.0, {"axis_sides": [sa, sb]}


def eyeline(a: dict[str, Any], b: dict[str, Any]) -> Result:
    """Shot and reverse shot of two people: their looks should point in opposite screen directions."""
    pa, pb = a.get("primary_subject"), b.get("primary_subject")
    if pa is None or pb is None or pa == pb:
        return NA, {}
    for angle in (a, b):
        size = angle.get("shot_size")
        if size is not None and SIZE_INDEX[size] < SIZE_INDEX["medium"]:
            return NA, {}
    la, lb = a.get("look"), b.get("look")
    if la is None or lb is None:
        return None, {}
    if la == "camera" or lb == "camera" or la != lb:
        return 0.0, {"looks": [la, lb]}
    return 1.0, {"looks": [la, lb]}


def hold(seg: dict[str, Any], profile: dict[str, Any]) -> Result:
    """A segment shorter than the minimum hold reads as a flash rather than a deliberate cut."""
    h = profile["hold"]
    floor = h["min_hold_s"] * h["saturation_ratio"]
    value = 1.0 - ramp(seg["duration"], floor, h["min_hold_s"])
    return value, {"hold_s": round(seg["duration"], 3), "min_hold_s": h["min_hold_s"]}


def color(a: dict[str, Any], b: dict[str, Any], profile: dict[str, Any]) -> Result:
    """Colour temperature, exposure and colour space differences between two different cameras."""
    ca, cb = a.get("color"), b.get("color")
    if not ca or not cb:
        return None, {}
    c = profile["color"]
    parts: list[float] = []
    measures: dict[str, Any] = {}
    if "temp_k" in ca and "temp_k" in cb:
        measures["temp_delta_k"] = abs(ca["temp_k"] - cb["temp_k"])
        parts.append(ramp(measures["temp_delta_k"], c["temp_tolerance_k"], c["temp_saturation_k"]))
    if "exposure_ev" in ca and "exposure_ev" in cb:
        measures["ev_delta"] = round(abs(ca["exposure_ev"] - cb["exposure_ev"]), 3)
        parts.append(ramp(measures["ev_delta"], c["ev_tolerance"], c["ev_saturation"]))
    if "color_space" in ca and "color_space" in cb:
        measures["color_space"] = [ca["color_space"], cb["color_space"]]
        parts.append(0.0 if ca["color_space"] == cb["color_space"] else 1.0)
    return (max(parts) if parts else None), measures


def audio(seg_a: dict[str, Any], seg_b: dict[str, Any], a: dict[str, Any], b: dict[str, Any],
          profile: dict[str, Any]) -> Result:
    """Switching the audio source at a cut steps the level and room tone; the programme sound should stay put."""
    p = profile["audio"]
    source_a = seg_a.get("audio_source") or a.get("audio", {}).get("source_id")
    source_b = seg_b.get("audio_source") or b.get("audio", {}).get("source_id")
    parts: list[float] = []
    measures: dict[str, Any] = {"audio_sources": [source_a, source_b]}
    if source_a is not None and source_b is not None:
        parts.append(0.0 if source_a == source_b else p["source_mismatch"])
    tone_a, tone_b = a.get("audio", {}).get("room_tone_db"), b.get("audio", {}).get("room_tone_db")
    if tone_a is not None and tone_b is not None:
        measures["tone_delta_db"] = round(abs(tone_a - tone_b), 2)
        parts.append(ramp(measures["tone_delta_db"], p["tone_tolerance_db"], p["tone_saturation_db"]))
    return (max(parts) if parts else None), measures


def availability(seg: dict[str, Any], angle: dict[str, Any], profile: dict[str, Any], fps: float) -> Result:
    """Seconds of the segment that fall outside the ranges in which the angle actually has footage."""
    ranges = angle.get("available")
    if ranges is None:
        return None, {"uncovered_s": None}
    covered = sum(max(0.0, min(seg["end"], hi) - max(seg["start"], lo)) for lo, hi in ranges)
    uncovered = max(0.0, seg["duration"] - covered)
    value = ramp(uncovered, 0.5 / fps, profile["availability"]["saturation_s"])
    return value, {"uncovered_s": round(uncovered, 3)}
