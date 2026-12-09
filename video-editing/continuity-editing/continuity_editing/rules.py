"""Raw continuity measurements and per-rule risk values for one cut a -> b.

Every rule returns a value in 0..1 (0 matches, 1 is a clear break) or ``None`` when
the annotations needed to judge it are missing. ``None`` is never counted as a match.
"""
from __future__ import annotations

from typing import Any

from .util import clamp01
from .validation import SHOT_SIZES, TIMES_OF_DAY

LATERAL = {"left": "right", "right": "left"}
DEPTH = {"toward": "away", "away": "toward"}


def _ramp(value: float, tolerance: float, saturation: float) -> float:
    """0 up to ``tolerance``, 1 at ``saturation``, linear between."""
    if value <= tolerance:
        return 0.0
    if saturation <= tolerance:
        return 1.0
    return clamp01((value - tolerance) / (saturation - tolerance))


def same_subject(a: dict[str, Any], b: dict[str, Any]) -> bool | None:
    """True or False when both shots name a subject, None when either does not."""
    if "subject_id" in a and "subject_id" in b:
        return a["subject_id"] == b["subject_id"]
    return None


def angle_delta(a: dict[str, Any], b: dict[str, Any]) -> float | None:
    """Smallest angle in degrees between the two camera positions around the subject."""
    if "camera_angle_deg" not in a or "camera_angle_deg" not in b:
        return None
    delta = abs(a["camera_angle_deg"] - b["camera_angle_deg"]) % 360
    return round(min(delta, 360 - delta), 4)


def size_step(a: dict[str, Any], b: dict[str, Any]) -> int | None:
    """Absolute difference in shot-size steps (0 = same size)."""
    if "shot_size" not in a or "shot_size" not in b:
        return None
    return abs(SHOT_SIZES.index(a["shot_size"]) - SHOT_SIZES.index(b["shot_size"]))


def axis(a: dict[str, Any], b: dict[str, Any]) -> float | None:
    """1.0 when the camera sits on opposite sides of the 180 degree line."""
    if "axis_side" not in a or "axis_side" not in b:
        return None
    return 0.0 if a["axis_side"] == b["axis_side"] else 1.0


def screen_direction(a: dict[str, Any], b: dict[str, Any]) -> float | None:
    """Whether travel or facing direction flips across the cut."""
    out = a.get("screen_direction", {}).get("tail")
    inc = b.get("screen_direction", {}).get("head")
    if out is None or inc is None or same_subject(a, b) is False:
        return None
    if out == "static" or inc == "static":
        return 0.0
    if LATERAL.get(out) == inc:
        return 1.0
    if DEPTH.get(out) == inc:
        return 0.5
    return 0.0 if out == inc else 0.3


def eyeline(a: dict[str, Any], b: dict[str, Any], profile: dict[str, Any]) -> float | None:
    """Shot/reverse-shot looks must face each other and sit at one height."""
    if not b.get("reverse_shot"):
        return None
    r = profile["rules"]
    ea, eb = a.get("eyeline", {}), b.get("eyeline", {})
    parts: list[float] = []
    if ea.get("direction") in LATERAL and eb.get("direction") in LATERAL:
        parts.append(1.0 if ea["direction"] == eb["direction"] else 0.0)
    if "elevation_deg" in ea and "elevation_deg" in eb:
        diff = abs(ea["elevation_deg"] - eb["elevation_deg"])
        parts.append(0.8 * _ramp(diff, r["eyeline_elev_tolerance_deg"], r["eyeline_elev_saturation_deg"]))
    return max(parts) if parts else None


def action_gap(a: dict[str, Any], b: dict[str, Any]) -> float | None:
    """Signed phase gap: positive means action was skipped, negative means repeated."""
    act, bct = a.get("action"), b.get("action")
    if not act or not bct or act["id"] != bct["id"]:
        return None
    return round(bct["phase_start"] - act["phase_end"], 4)


def action_match(gap: float | None, profile: dict[str, Any]) -> float | None:
    """Risk from a skipped or repeated slice of one continuous action."""
    if gap is None:
        return None
    r = profile["rules"]
    if gap >= 0:
        return _ramp(gap, r["phase_tolerance"], r["skip_saturation"])
    return _ramp(-gap, r["phase_tolerance"], r["repeat_saturation"])


def angle_size_rule(a: dict[str, Any], b: dict[str, Any], profile: dict[str, Any]) -> float | None:
    """Cuts between near-identical angles and sizes of one subject read as a jump."""
    steps, delta = size_step(a, b), angle_delta(a, b)
    if steps is None or same_subject(a, b) is False:
        return None
    if steps >= 2:
        return 0.0
    if delta is None:
        return None
    limit = profile["rules"]["angle_rule_deg"]
    shortfall = clamp01((limit - delta) / limit)
    return clamp01(shortfall * (1.0 - 0.5 * steps))


def position(a: dict[str, Any], b: dict[str, Any], profile: dict[str, Any]) -> tuple[float | None, float | None]:
    """Return ``(shift, risk)`` for a subject that moves across the frame between shots."""
    steps = size_step(a, b)
    if "screen_x" not in a or "screen_x" not in b or same_subject(a, b) is False:
        return None, None
    shift = round(b["screen_x"] - a["screen_x"], 4)
    if steps is not None and steps >= 2:
        return shift, 0.0
    r = profile["rules"]
    return shift, _ramp(abs(shift), r["position_tolerance"], r["position_saturation"])


def item_mismatches(a: dict[str, Any], b: dict[str, Any], key: str) -> list[dict[str, Any]] | None:
    """States that differ for items annotated in both shots; None without shared items."""
    left, right = a.get(key), b.get(key)
    if not left or not right:
        return None
    critical = set(a.get("critical_props", [])) | set(b.get("critical_props", []))
    shared = sorted(set(left) & set(right))
    if not shared:
        return None
    return [{"item": name, "from": left[name], "to": right[name], "critical": name in critical}
            for name in shared if left[name] != right[name]]


def item_risk(mismatches: list[dict[str, Any]] | None, profile: dict[str, Any]) -> float | None:
    """Weighted share of changed props or wardrobe; any critical item counts fully."""
    if mismatches is None:
        return None
    w = profile["items"]
    total = sum(w["critical_weight"] if m["critical"] else w["minor_weight"] for m in mismatches)
    return clamp01(total)


def lighting_deltas(a: dict[str, Any], b: dict[str, Any]) -> dict[str, float]:
    """Signed lighting differences (b - a) for the cues both shots annotate."""
    la, lb = a.get("lighting", {}), b.get("lighting", {})
    out: dict[str, float] = {}
    if "color_temp_k" in la and "color_temp_k" in lb:
        out["temp_k"] = round(lb["color_temp_k"] - la["color_temp_k"], 2)
    if "exposure_ev" in la and "exposure_ev" in lb:
        out["ev"] = round(lb["exposure_ev"] - la["exposure_ev"], 3)
    if "key_azimuth_deg" in la and "key_azimuth_deg" in lb:
        raw = abs(lb["key_azimuth_deg"] - la["key_azimuth_deg"]) % 360
        out["azimuth_deg"] = round(min(raw, 360 - raw), 2)
    return out


def lighting(deltas: dict[str, float], profile: dict[str, Any]) -> float | None:
    """Worst single lighting cue, because the eye catches the largest one."""
    p = profile["lighting"]
    parts = []
    if "temp_k" in deltas:
        parts.append(_ramp(abs(deltas["temp_k"]), p["temp_tolerance_k"], p["temp_saturation_k"]))
    if "ev" in deltas:
        parts.append(_ramp(abs(deltas["ev"]), p["ev_tolerance"], p["ev_saturation"]))
    if "azimuth_deg" in deltas:
        parts.append(_ramp(deltas["azimuth_deg"], p["azimuth_tolerance_deg"], p["azimuth_saturation_deg"]))
    return max(parts) if parts else None


def tone_delta(a: dict[str, Any], b: dict[str, Any]) -> float | None:
    """Room-tone level change in dB (b - a)."""
    sa, sb = a.get("sound", {}), b.get("sound", {})
    if "room_tone_db" in sa and "room_tone_db" in sb:
        return round(sb["room_tone_db"] - sa["room_tone_db"], 2)
    return None


def sound(a: dict[str, Any], b: dict[str, Any], delta: float | None, profile: dict[str, Any]) -> float | None:
    """Room tone, ambience bed and music continuity across the cut."""
    p = profile["sound"]
    sa, sb = a.get("sound", {}), b.get("sound", {})
    parts = []
    if delta is not None:
        parts.append(_ramp(abs(delta), p["tone_tolerance_db"], p["tone_saturation_db"]))
    if "ambience_id" in sa and "ambience_id" in sb:
        parts.append(0.0 if sa["ambience_id"] == sb["ambience_id"] else p["ambience_mismatch"])
    if "music_id" in sa and "music_id" in sb:
        parts.append(0.0 if sa["music_id"] == sb["music_id"] else p["music_mismatch"])
    return max(parts) if parts else None


def time_of_day(a: dict[str, Any], b: dict[str, Any]) -> float | None:
    """Time of day must not move inside one scene; circular distance on the day cycle."""
    if "time_of_day" not in a or "time_of_day" not in b:
        return None
    n = len(TIMES_OF_DAY)
    raw = abs(TIMES_OF_DAY.index(a["time_of_day"]) - TIMES_OF_DAY.index(b["time_of_day"]))
    distance = min(raw, n - raw)
    return 0.0 if distance == 0 else (0.5 if distance == 1 else 1.0)
