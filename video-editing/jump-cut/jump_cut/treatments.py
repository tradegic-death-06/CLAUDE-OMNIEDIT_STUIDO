"""Ranked, parameterised fixes for one cut. Every number comes from the profile or the input."""
from __future__ import annotations

import math
from typing import Any

from . import audio, geometry


def build(a: dict[str, Any], b: dict[str, Any], frame: dict[str, float], profile: dict[str, Any],
          measures: dict[str, Any], comps: dict[str, float | None], intent: str,
          covers: list[str]) -> list[dict[str, Any]]:
    """Return treatments ordered by priority (1 = do first); empty when the cut is clean."""
    out: list[dict[str, Any]] = []
    tail, head = audio.edge_pair(a, b)
    pop = comps.get("visual_pop")
    pop_matters = intent != "stylistic" and pop is not None and pop >= 0.5
    covered = any(c in covers for c in ("cutaway", "overlay"))

    if tail.get("state") == "mid_word" or head.get("state") == "mid_word":
        out.append({
            "priority": 1, "type": "move_cut_to_word_edge", "parameters": {},
            "reason": "A word is cut through. Move the edit point to the nearest word boundary "
                      "or pause, then re-annotate the edge state and run the analysis again."})

    if pop_matters and not covered and measures["same_setup"] is not False:
        plan = geometry.plan_punch_in(a, b, frame, profile)
        if plan is not None:
            out.append({
                "priority": 2, "type": "punch_in", "parameters": plan,
                "reason": "Frame and subject size barely change across the cut, so the skip in "
                          "time reads as a glitch. Change the subject size by at least "
                          f"{profile['visual']['min_scale_change']:.0%}."})
    if pop_matters and not covered and measures["same_setup"] is False:
        out.append({
            "priority": 2, "type": "change_camera_angle_or_size",
            "parameters": {"angle_delta_deg": measures["angle_delta"],
                           "rule_deg": profile["visual"]["angle_rule_deg"]},
            "reason": "The two setups differ by less than the angle rule and the subject size "
                      "is similar; it will still read as a jump."})

    removed = measures["removed_s"]
    if not covered and removed is not None and removed >= profile["gap"]["cutaway_s"] \
            and (pop or 0) > 0.25:
        out.append({
            "priority": 3, "type": "cutaway", "parameters": {"removed_s": round(removed, 3)},
            "reason": f"{removed:.1f} s of source time is skipped. A cutaway or overlay carries "
                      "a long time skip better than a bare cut."})

    if (comps.get("audio_edge") or 0) > 0.1 or (comps.get("speech_integrity") or 0) >= 0.25:
        out.append({"priority": 4, "type": "audio_crossfade",
                    "parameters": audio.crossfade_plan(tail, head, frame["fps"], profile),
                    "reason": "Both audio edges need a fade so the edit does not click or "
                              "change the background noise abruptly."})

    pause = audio.pause_plan(tail, head, measures["pause_total_s"], profile)
    if pause is not None and (comps.get("pause_rhythm") or 0) > 0:
        out.append({"priority": 5, "type": f"{pause['action']}_pause", "parameters": pause,
                    "reason": "The remaining pause is outside the profile range "
                              f"({profile['pause']['min_s']} to {profile['pause']['max_s']} s)."})

    if pop_matters and "audio_bridge" not in covers and (comps.get("speech_integrity") or 0) < 0.5 \
            and head.get("state") in ("pause", "breath", "word_boundary"):
        lead_ms = profile["audio"]["bridge_lead_ms"]
        out.append({"priority": 6, "type": "audio_lead_bridge",
                    "parameters": {"lead_ms": lead_ms,
                                   "lead_frames": max(1, math.ceil(lead_ms / 1000.0 * frame["fps"])),
                                   "needs_incoming_handle_s": round(lead_ms / 1000.0, 3)},
                    "reason": "Let the incoming voice start before the picture cut so the ear "
                              "carries the viewer across the visual skip."})

    if (comps.get("motion_integrity") or 0) >= 0.5:
        out.append({"priority": 7, "type": "cut_on_settled_frame", "parameters": {},
                    "reason": "The subject is moving at the cut. Move the cut point to a frame "
                              "where the subject has settled, or cut on matching motion."})
    return sorted(out, key=lambda item: item["priority"])
