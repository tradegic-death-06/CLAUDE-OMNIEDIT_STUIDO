"""Numbered fixes for a cut that breaks continuity, worst component first."""
from __future__ import annotations

from typing import Any

from .scoring import COMPONENTS

ACT_AT = 0.35  # adjusted component value from which a fix is proposed


def _fix(kind: str, reason: str, **parameters: Any) -> dict[str, Any]:
    return {"type": kind, "reason": reason, "parameters": parameters}


def _axis(a: dict[str, Any], b: dict[str, Any], p: dict[str, Any], covers: list[str]) -> list[dict[str, Any]]:
    t = p["treatment"]
    fixes = [_fix("insert_neutral_shot",
                  "Reset the axis with a head-on or tail-on shot of the subject before the incoming shot.",
                  duration_s=t["neutral_shot_s"], between=[a["id"], b["id"]])]
    if "camera_move" not in covers:
        fixes.append(_fix("use_same_side_coverage",
                          f"Replace {b['id']} with a take shot from side {a.get('axis_side', 'A')} of the line.",
                          required_axis_side=a.get("axis_side")))
    fixes.append(_fix("mirror_incoming_shot",
                      "Last resort: flip the incoming shot horizontally; check text, logos, rings and hair partings first.",
                      flip="horizontal", shot=b["id"]))
    return fixes


def _direction(a: dict[str, Any], b: dict[str, Any], p: dict[str, Any], covers: list[str]) -> list[dict[str, Any]]:
    out = a.get("screen_direction", {}).get("tail")
    inc = b.get("screen_direction", {}).get("head")
    return [_fix("insert_neutral_shot",
                 f"Travel flips from {out} to {inc}; show the subject turning or coming head-on first.",
                 duration_s=p["treatment"]["neutral_shot_s"], between=[a["id"], b["id"]]),
            _fix("mirror_incoming_shot", f"Flip {b['id']} so travel continues {out}.",
                 flip="horizontal", shot=b["id"], resulting_direction=out)]


def _eyeline(a: dict[str, Any], b: dict[str, Any], p: dict[str, Any], measures: dict[str, Any]) -> list[dict[str, Any]]:
    fixes = []
    ea, eb = a.get("eyeline", {}), b.get("eyeline", {})
    if ea.get("direction") in ("left", "right") and ea.get("direction") == eb.get("direction"):
        fixes.append(_fix("mirror_incoming_shot",
                          f"Both shots look {ea['direction']}; the pair does not face each other. Flip the incoming shot.",
                          flip="horizontal", shot=b["id"], resulting_direction="right" if ea["direction"] == "left" else "left"))
    if "elevation_deg" in ea and "elevation_deg" in eb:
        diff = ea["elevation_deg"] - eb["elevation_deg"]
        t = p["treatment"]
        shift = round(min(abs(diff) * t["eyeline_y_pct_per_deg"], t["eyeline_y_max_pct"]), 2)
        if abs(diff) > p["rules"]["eyeline_elev_tolerance_deg"]:
            fixes.append(_fix("reframe_vertical",
                              f"Eyelines differ by {abs(diff):.1f} degrees; nudge the incoming shot "
                              f"{'up' if diff > 0 else 'down'} to match.",
                              shot=b["id"], shift_y_pct=shift if diff > 0 else -shift, elevation_delta_deg=round(diff, 2)))
    return fixes or [_fix("review_eyelines", "Check that each look lands on the other character's position.", shot=b["id"])]


def _action(a: dict[str, Any], b: dict[str, Any], measures: dict[str, Any]) -> list[dict[str, Any]]:
    gap = measures["action_gap"]
    duration = b.get("action", {}).get("duration_s") or a.get("action", {}).get("duration_s")
    seconds = None if duration is None else round(abs(gap) * duration, 3)
    if gap > 0:
        return [_fix("restore_skipped_action",
                     f"{gap:.0%} of the action is missing between the shots; start the incoming shot earlier.",
                     shot=b["id"], phase_gap=gap, move_in_point_earlier_s=seconds),
                _fix("cover_with_cutaway", "Or hide the skip behind a cutaway of the same moment.",
                     between=[a["id"], b["id"]])]
    return [_fix("trim_repeated_action",
                 f"{-gap:.0%} of the action plays twice; trim the incoming head.",
                 shot=b["id"], phase_overlap=-gap, trim_head_s=seconds)]


def _angle(a: dict[str, Any], b: dict[str, Any], p: dict[str, Any], measures: dict[str, Any]) -> list[dict[str, Any]]:
    limit = p["rules"]["angle_rule_deg"]
    delta = measures["angle_delta"] or 0.0
    return [_fix("change_angle_or_size",
                 f"Angle changes by {delta:.0f} degrees at a similar size; move the camera at least "
                 f"{max(limit - delta, 0):.0f} degrees more or step the shot size by one.",
                 shot=b["id"], extra_angle_deg=round(max(limit - delta, 0), 1), size_step=1),
            _fix("cover_with_cutaway", "Or break the similarity with a cutaway.", between=[a["id"], b["id"]],
                 duration_s=p["treatment"]["cutaway_s"])]


def _position(a: dict[str, Any], b: dict[str, Any], measures: dict[str, Any]) -> list[dict[str, Any]]:
    shift = measures["screen_shift"] or 0.0
    return [_fix("reframe_horizontal",
                 f"Subject jumps {abs(shift):.0%} of frame width; reposition the incoming shot.",
                 shot=b["id"], shift_x_pct=round(-shift * 100, 1))]


def _items(kind: str, mismatches: list[dict[str, Any]], a: dict[str, Any], b: dict[str, Any], p: dict[str, Any]) -> list[dict[str, Any]]:
    names = ", ".join(f"{m['item']} ({m['from']} -> {m['to']})" for m in mismatches)
    return [_fix("use_alternate_take", f"{kind.title()} differs: {names}. Pick a take where the state matches.",
                 shot=b["id"], items=[m["item"] for m in mismatches]),
            _fix("cover_with_cutaway", "Or cut away while the change is visible.", between=[a["id"], b["id"]],
                 duration_s=p["treatment"]["cutaway_s"])]


def _lighting(b: dict[str, Any], p: dict[str, Any], measures: dict[str, Any]) -> list[dict[str, Any]]:
    d, tol = measures["lighting_delta"], p["lighting"]
    params: dict[str, Any] = {"shot": b["id"]}
    if abs(d.get("temp_k", 0.0)) > tol["temp_tolerance_k"]:
        params["temperature_shift_k"] = round(-d["temp_k"], 1)
    if abs(d.get("ev", 0.0)) > tol["ev_tolerance"]:
        params["exposure_ev"] = round(-d["ev"], 3)
    reason = "Grade the incoming shot toward the outgoing one."
    if d.get("azimuth_deg", 0.0) > tol["azimuth_tolerance_deg"]:
        params["key_azimuth_delta_deg"] = d["azimuth_deg"]
        reason += f" The key light moves {d['azimuth_deg']:.0f} degrees; grading cannot fix direction, so prefer another take."
    return [_fix("match_grade", reason, **params)]


def _sound(b: dict[str, Any], p: dict[str, Any], measures: dict[str, Any], a: dict[str, Any]) -> list[dict[str, Any]]:
    delta = measures["tone_delta_db"]
    sa, sb = a.get("sound", {}), b.get("sound", {})
    long = (delta is not None and abs(delta) > p["sound"]["tone_saturation_db"] / 2) or \
        sa.get("ambience_id") != sb.get("ambience_id", sa.get("ambience_id"))
    params: dict[str, Any] = {"shot": b["id"],
                              "crossfade_ms": p["sound"]["long_crossfade_ms" if long else "crossfade_ms"]}
    if delta is not None:
        params["gain_db"] = round(-delta, 2)
    if sa.get("ambience_id") != sb.get("ambience_id", sa.get("ambience_id")):
        params["lay_ambience"] = sa.get("ambience_id")
    return [_fix("bridge_sound", "Room tone or ambience changes at the cut; bridge it with an overlapping bed.", **params)]


def _time(a: dict[str, Any], b: dict[str, Any], p: dict[str, Any]) -> list[dict[str, Any]]:
    return [_fix("insert_time_transition",
                 f"Time of day moves from {a['time_of_day']} to {b['time_of_day']} inside one scene; "
                 "mark the jump or reorder the shots.",
                 duration_s=p["treatment"]["transition_s"], style="dissolve", between=[a["id"], b["id"]])]


def build(a: dict[str, Any], b: dict[str, Any], profile: dict[str, Any], measures: dict[str, Any],
          adjusted: dict[str, float | None], covers: list[str]) -> list[dict[str, Any]]:
    """Return the fixes for every component at or above ``ACT_AT``, worst first."""
    order = sorted((k for k in COMPONENTS if adjusted.get(k) is not None and adjusted[k] >= ACT_AT),
                   key=lambda k: (-adjusted[k], COMPONENTS.index(k)))
    plan: list[dict[str, Any]] = []
    for key in order:
        if key == "axis":
            fixes = _axis(a, b, profile, covers)
        elif key == "screen_direction":
            fixes = _direction(a, b, profile, covers)
        elif key == "eyeline":
            fixes = _eyeline(a, b, profile, measures)
        elif key == "action_match":
            fixes = _action(a, b, measures)
        elif key == "angle_size_rule":
            fixes = _angle(a, b, profile, measures)
        elif key == "position":
            fixes = _position(a, b, measures)
        elif key == "props":
            fixes = _items("props", measures["prop_mismatches"], a, b, profile)
        elif key == "wardrobe":
            fixes = _items("wardrobe", measures["wardrobe_mismatches"], a, b, profile)
        elif key == "lighting":
            fixes = _lighting(b, profile, measures)
        elif key == "sound":
            fixes = _sound(b, profile, measures, a)
        else:
            fixes = _time(a, b, profile)
        for fix in fixes:
            fix["component"] = key
            plan.append(fix)
    for number, fix in enumerate(plan, 1):
        fix["priority"] = number
    return plan
