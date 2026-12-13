"""Rules that score one candidate cut: the same action seen at the end of one shot and the start of the next."""
from __future__ import annotations

from math import acos, degrees, hypot
from typing import Any

from .util import clamp01
from .validation import PHASE_ORDER, SHOT_SIZES

COMPONENTS = ("phase", "position", "direction", "velocity", "room", "cut_point", "framing")
WEIGHTS = {"phase": 0.20, "position": 0.12, "direction": 0.22, "velocity": 0.13, "room": 0.08,
           "cut_point": 0.15, "framing": 0.10}
POSITION_SCALE = 0.35          # normalised image units at which position agreement reaches zero
STILL_MOTION = 0.02            # motion vector length below which the subject is treated as still
DIRECTION_FREE_DEG, DIRECTION_FULL_DEG = 20.0, 90.0
VELOCITY_FREE, VELOCITY_FULL = 0.15, 0.60     # relative speed difference
STILL_VELOCITY = 0.05
ANGLE_RULE_DEG = 30.0
STRONG_AT, WORKABLE_AT = 80.0, 60.0
DEFAULT_MIN_ROOM_S = {"seamless_continuity": 0.5, "accelerated_action": 0.25, "dramatic_emphasis": 0.75}

# How well a phase works as the point where a cut happens (1 = ideal).
CUT_POINT = {"seamless_continuity": {"preparation": 0.2, "initiation": 0.7, "movement": 1.0, "contact": 0.8,
                                     "follow_through": 0.6, "recovery": 0.3, "completion": 0.1},
             "accelerated_action": {"preparation": 0.3, "initiation": 1.0, "movement": 1.0, "contact": 0.7,
                                    "follow_through": 0.5, "recovery": 0.2, "completion": 0.1},
             "dramatic_emphasis": {"preparation": 0.3, "initiation": 0.6, "movement": 0.8, "contact": 1.0,
                                   "follow_through": 0.9, "recovery": 0.4, "completion": 0.2}}


def ramp(value: float, free: float, full: float) -> float:
    """0 up to ``free``, 1 from ``full``, linear between."""
    if value <= free:
        return 0.0
    if value >= full:
        return 1.0
    return (value - free) / (full - free)


def phase(a: dict[str, Any], b: dict[str, Any], intent: str) -> tuple[float | None, dict[str, Any]]:
    """Return the phase agreement, or ``None`` when the pair is not a plausible cut."""
    delta = PHASE_ORDER[b["phase"]] - PHASE_ORDER[a["phase"]]
    if delta == 0:
        return 1.0, {"phase_delta": 0}
    if delta == 1:
        return (0.9 if intent == "accelerated_action" else 0.65), {"phase_delta": 1}
    if delta == -1:
        return 0.35, {"phase_delta": -1}
    return None, {"phase_delta": delta}


def position(a: dict[str, Any], b: dict[str, Any]) -> tuple[float | None, dict[str, Any]]:
    if a["position"] is None or b["position"] is None:
        return None, {"position_distance": None}
    distance = hypot(a["position"][0] - b["position"][0], a["position"][1] - b["position"][1])
    return clamp01(1.0 - distance / POSITION_SCALE), {"position_distance": round(distance, 5)}


def direction(a: dict[str, Any], b: dict[str, Any]) -> tuple[float | None, dict[str, Any]]:
    """Angle between the two motion vectors; a reversal means the subject changes screen direction."""
    if a["motion"] is None or b["motion"] is None:
        return None, {"motion_angle_deg": None, "motion_distance": None}
    (ax, ay), (bx, by) = a["motion"], b["motion"]
    distance = round(hypot(ax - bx, ay - by), 5)
    na, nb = hypot(ax, ay), hypot(bx, by)
    if na < STILL_MOTION and nb < STILL_MOTION:
        return None, {"motion_angle_deg": None, "motion_distance": distance, "both_still": True}
    if na < STILL_MOTION or nb < STILL_MOTION:
        return 0.0, {"motion_angle_deg": None, "motion_distance": distance, "one_still": True}
    cosine = max(-1.0, min(1.0, (ax * bx + ay * by) / (na * nb)))
    angle = degrees(acos(cosine))
    return 1.0 - ramp(angle, DIRECTION_FREE_DEG, DIRECTION_FULL_DEG), \
        {"motion_angle_deg": round(angle, 2), "motion_distance": distance}


def velocity(a: dict[str, Any], b: dict[str, Any]) -> tuple[float | None, dict[str, Any]]:
    if a["velocity"] is None or b["velocity"] is None:
        return None, {"velocity_delta": None, "velocity_ratio": None}
    top = max(a["velocity"], b["velocity"])
    delta = abs(a["velocity"] - b["velocity"])
    if top < STILL_VELOCITY:
        return 1.0, {"velocity_delta": round(delta, 5), "velocity_ratio": 0.0}
    ratio = delta / top
    return 1.0 - ramp(ratio, VELOCITY_FREE, VELOCITY_FULL), \
        {"velocity_delta": round(delta, 5), "velocity_ratio": round(ratio, 4)}


def room(out_shot: dict[str, Any], a: dict[str, Any], in_shot: dict[str, Any], b: dict[str, Any],
         fps: float, min_room_s: float) -> tuple[float, dict[str, Any]]:
    """Picture available before the cut in the outgoing shot and after it in the incoming shot."""
    before = a["frame"] / fps
    after = (in_shot["duration_frames"] - 1 - b["frame"]) / fps
    value = 1.0 if min_room_s <= 0 else clamp01(min(before, after) / min_room_s)
    return value, {"outgoing_room_s": round(before, 3), "incoming_room_s": round(after, 3),
                   "min_room_s": min_room_s}


def cut_point(a: dict[str, Any], b: dict[str, Any], intent: str) -> tuple[float, dict[str, Any]]:
    """A cut should fall on the action, not on a pause before or after it."""
    table = CUT_POINT[intent]
    value = (table[a["phase"]] + table[b["phase"]]) / 2
    stalled = a["velocity"] is not None and b["velocity"] is not None \
        and max(a["velocity"], b["velocity"]) < STILL_VELOCITY
    if stalled:
        value *= 0.5
    return value, {"cut_on_stillness": stalled}


def framing(out_shot: dict[str, Any], in_shot: dict[str, Any]) -> tuple[float | None, dict[str, Any]]:
    """Cutting on action still reads as a jump if the new shot barely differs in angle and size."""
    if "camera_angle_deg" not in out_shot or "camera_angle_deg" not in in_shot \
            or "shot_size" not in out_shot or "shot_size" not in in_shot:
        return None, {"angle_delta": None, "size_step": None}
    raw = abs(out_shot["camera_angle_deg"] - in_shot["camera_angle_deg"])
    delta = min(raw, 360 - raw)
    step = abs(SHOT_SIZES.index(out_shot["shot_size"]) - SHOT_SIZES.index(in_shot["shot_size"]))
    risk = clamp01((ANGLE_RULE_DEG - delta) / ANGLE_RULE_DEG) * {0: 1.0, 1: 0.5}.get(step, 0.0)
    return 1.0 - risk, {"angle_delta": round(delta, 2), "size_step": step}


def combine(values: dict[str, float | None]) -> tuple[float, float]:
    """Weighted mean of the components that have data (0-100) and the share of weight that had data."""
    known = {k: WEIGHTS[k] for k in COMPONENTS if values.get(k) is not None}
    weight = sum(known.values())
    if weight <= 0:
        return 0.0, 0.0
    score = 100.0 * sum(values[k] * w for k, w in known.items()) / weight
    return round(score, 2), round(weight, 3)


def grade(score: float) -> str:
    return "strong" if score >= STRONG_AT else "workable" if score >= WORKABLE_AT else "weak"


def diagnostics(values: dict[str, float | None], m: dict[str, Any], intent: str) -> list[str]:
    """Plain-language warnings for every component that is clearly off."""
    notes: list[str] = []
    if m.get("phase_delta") == 1:
        notes.append("Cut bridges adjacent action phases; inspect frame-level timing.")
    elif m.get("phase_delta") == -1:
        notes.append("Incoming shot shows an earlier phase than the outgoing shot; the action will repeat.")
    if m.get("position_distance") is not None and m["position_distance"] > POSITION_SCALE:
        notes.append("Subject position changes substantially across the cut.")
    angle = m.get("motion_angle_deg")
    if angle is not None and angle >= DIRECTION_FULL_DEG:
        notes.append(f"Screen direction reverses across the cut ({angle:.0f} degrees); check the line of action.")
    elif angle is not None and angle > DIRECTION_FREE_DEG * 2:
        notes.append(f"Motion direction turns {angle:.0f} degrees across the cut.")
    if m.get("one_still"):
        notes.append("One shot shows the subject moving and the other still; the motion will appear to stop or start.")
    if m.get("velocity_ratio") is not None and m["velocity_ratio"] >= VELOCITY_FULL:
        notes.append("Velocity mismatch may create a speed jump.")
    if m.get("outgoing_room_s") is not None and values.get("room") is not None and values["room"] < 1.0:
        notes.append(f"Little picture around the cut ({m['outgoing_room_s']} s before, {m['incoming_room_s']} s after; "
                     f"wanted {m['min_room_s']} s).")
    if m.get("cut_on_stillness"):
        notes.append("Both shots show the subject nearly still; this is not a cut on action.")
    elif values.get("cut_point") is not None and values["cut_point"] < 0.5:
        notes.append("The cut falls in a weak phase for cutting on action.")
    if m.get("size_step") is not None and values.get("framing") is not None and values["framing"] < 0.5:
        notes.append(f"Framing changes only {m['angle_delta']} degrees and {m['size_step']} size step(s); "
                     "the cut may read as a jump cut.")
    return notes
