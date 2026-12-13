"""Numbered fixes for a cut that needs attention.

Swap suggestions are what-if runs: the incoming segment is re-scored with every other
angle, and only angles that have footage for the whole segment and score lower are
offered. Nothing here edits a timeline.
"""
from __future__ import annotations

from typing import Any

from . import rules, scoring

TREAT_FROM = 0.25  # a component below this is not worth a numbered fix
PRIORITY = ("availability", "sync", "speaker_match", "axis", "eyeline", "angle_rule",
            "hold", "color", "audio")


def alternatives(a_seg: dict[str, Any], b_seg: dict[str, Any], angles: dict[str, Any],
                 speech: list[dict[str, Any]] | None, profile: dict[str, Any], intent: str,
                 fps: float, current_risk: float, only: str | None = None) -> list[dict[str, Any]]:
    """Other angles that would score lower for the incoming segment, best first (at most three)."""
    found = []
    for angle_id in angles:
        if angle_id in (b_seg["angle"], a_seg["angle"]):
            continue
        trial = dict(b_seg, angle=angle_id)
        raw, na, _ = scoring.components(a_seg, trial, angles, speech, profile, fps)
        if (raw["availability"] or 0.0) >= TREAT_FROM:
            continue
        if only is not None and (raw[only] or 0.0) >= TREAT_FROM:
            continue
        adjusted = scoring.apply_cover(raw, trial["covers"])
        score, _ = scoring.risk(adjusted, na, profile, intent)
        if score < current_risk:
            found.append({"angle": angle_id, "risk": round(score, 1)})
    return sorted(found, key=lambda item: (item["risk"], item["angle"]))[:3]


def speakers_off_screen(seg: dict[str, Any], angle: dict[str, Any],
                        speech: list[dict[str, Any]] | None) -> list[str]:
    """Speakers heard during the segment but not shown, longest first."""
    totals: dict[str, float] = {}
    for item in speech or []:
        overlap = min(seg["end"], item["end"]) - max(seg["start"], item["start"])
        if overlap > 0 and item["speaker_id"] not in angle["subjects"]:
            totals[item["speaker_id"]] = totals.get(item["speaker_id"], 0.0) + overlap
    return [who for who, _ in sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))]


def build(a_seg: dict[str, Any], b_seg: dict[str, Any], angles: dict[str, Any],
          speech: list[dict[str, Any]] | None, profile: dict[str, Any], intent: str, fps: float,
          measures: dict[str, Any], adjusted: dict[str, float | None],
          current_risk: float) -> list[dict[str, Any]]:
    """Return the numbered fixes for the cut a_seg -> b_seg, most urgent first."""
    a, b = angles[a_seg["angle"]], angles[b_seg["angle"]]
    plan: list[dict[str, Any]] = []

    def fix(component: str, kind: str, reason: str, **parameters: Any) -> None:
        plan.append({"priority": len(plan) + 1, "type": kind, "component": component,
                     "reason": reason, "parameters": parameters})

    def active(key: str) -> bool:
        return (adjusted.get(key) or 0.0) >= TREAT_FROM

    def swap(only: str | None = None) -> list[dict[str, Any]]:
        return alternatives(a_seg, b_seg, angles, speech, profile, intent, fps, current_risk, only)

    if active("availability"):
        fix("availability", "replace_unavailable_angle",
            f"{b['id']} has no footage for {measures['uncovered_s']} s of this segment.",
            angle=b["id"], uncovered_s=measures["uncovered_s"], alternatives=swap())
    if active("sync"):
        err = measures["sync_error_ms"]
        fix("sync", "resync_angle",
            f"{b['id']} may be {err:.0f} ms out of sync with the programme audio "
            f"(limit {measures['sync_tolerance_ms']:.0f} ms).",
            angle=b["id"], error_ms=err, error_frames=round(err / 1000.0 * fps, 1),
            drift_ppm=b["sync"]["drift_ppm"], method="waveform cross-correlation against the programme audio",
            check_points_s=[round(b_seg["start"], 3), round(b_seg["end"], 3)])
    if active("speaker_match"):
        off = speakers_off_screen(b_seg, b, speech)
        options = swap("speaker_match")
        fix("speaker_match", "cut_to_speaker",
            f"{measures['off_speaker_s']} s of speech in this segment has no speaker on screen "
            f"(allowance {measures['reaction_allowance_s']} s).",
            speakers_off_screen=off, off_speaker_s=measures["off_speaker_s"],
            alternatives=options, fallback="shorten the segment to the allowance or add a wide")
    if active("axis"):
        options = swap("axis")
        if options:
            fix("axis", "use_same_side_angle",
                f"{a['id']} and {b['id']} sit on opposite sides of the line of action.",
                from_side=a["axis_side"], to_side=b["axis_side"], alternatives=options)
        else:
            fix("axis", "insert_neutral_angle",
                f"No available angle shares the side of {a['id']}; bridge with an on-axis or wide angle.",
                from_side=a["axis_side"], to_side=b["axis_side"], bridge_s=1.5)
    if active("eyeline"):
        options = swap("eyeline")
        if options:
            fix("eyeline", "choose_opposite_look",
                "Both looks point the same way on screen, so the two people look away from each other.",
                looks=measures["looks"], alternatives=options)
        else:
            fix("eyeline", "mirror_incoming_angle",
                "Both looks point the same way and no other angle fixes it; mirror the incoming angle "
                "only after checking text, logos and hair partings.", looks=measures["looks"])
    if active("angle_rule"):
        fix("angle_rule", "change_angle_or_size",
            f"{a['id']} and {b['id']} frame the same subject only {measures['angle_delta']} degrees apart "
            f"at {measures['size_step']} size step(s); the cut reads as a jump.",
            angle_delta=measures["angle_delta"], size_step=measures["size_step"],
            rule_deg=profile["angle"]["angle_rule_deg"], alternatives=swap("angle_rule"))
    if active("hold"):
        need = profile["hold"]["min_hold_s"] - b_seg["duration"]
        fix("hold", "lengthen_hold",
            f"The segment holds {measures['hold_s']} s, below the {measures['min_hold_s']} s minimum.",
            hold_s=measures["hold_s"], extend_by_s=round(max(need, 0.0), 3),
            option="or merge the segment into the previous one")
    if active("color"):
        ca, cb = a.get("color", {}), b.get("color", {})
        params: dict[str, Any] = {}
        if "temp_k" in ca and "temp_k" in cb:
            params["temp_shift_k"] = round(ca["temp_k"] - cb["temp_k"], 1)
        if "exposure_ev" in ca and "exposure_ev" in cb:
            params["exposure_shift_ev"] = round(ca["exposure_ev"] - cb["exposure_ev"], 2)
        if "color_space" in measures and measures["color_space"][0] != measures["color_space"][1]:
            params["convert_color_space"] = {"from": measures["color_space"][1], "to": measures["color_space"][0]}
        fix("color", "match_grade", f"{b['id']} does not match {a['id']} in colour or exposure.", **params)
    if active("audio"):
        tone = measures.get("tone_delta_db", 0.0)
        sources = measures["audio_sources"]
        long = sources[0] != sources[1] and None not in sources \
            or tone >= profile["audio"]["tone_saturation_db"] / 2
        fix("audio", "bridge_audio",
            "The programme audio changes character at this cut; keep one source or crossfade it.",
            crossfade_ms=profile["audio"]["long_crossfade_ms" if long else "crossfade_ms"],
            keep_source=sources[0], tone_delta_db=tone)
    order = {key: i for i, key in enumerate(PRIORITY)}
    plan.sort(key=lambda item: order[item["component"]])
    for index, item in enumerate(plan, start=1):
        item["priority"] = index
    return plan
