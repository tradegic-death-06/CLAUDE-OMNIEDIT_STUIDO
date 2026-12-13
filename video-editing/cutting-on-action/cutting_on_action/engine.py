"""Deterministic analysis of candidate action-continuity edits.

The engine analyses supplied frame-level observations; it does not decode video.
"""
from __future__ import annotations

from typing import Any

from . import scoring
from .validation import validate_input

SCHEMA_VERSION = "2.0"
LIMITATIONS = (
    "The analysis works from supplied observations; it does not decode video or track subjects.",
    "Scores are heuristic rankings of how well two views of one action line up, not perceptual truth.",
    "Components with no data are left out of the score and lower the confidence; they are never counted as agreement.",
    "Frame offsets are shot-local and ignore timecode, handles, retiming and variable frame rate.",
    "Sound, performance and eyeline are not measured; review each candidate in the footage.",
)


def _unpaired(left: dict[str, Any], right: dict[str, Any]) -> list[dict[str, Any]]:
    """Actions seen on only one side, and actions seen on both sides with different subjects."""
    lk = {(e["action_id"], e["subject_id"]) for e in left["events"]}
    rk = {(e["action_id"], e["subject_id"]) for e in right["events"]}
    notes = []
    for action, subject in sorted(lk ^ rk):
        side = left["shot_id"] if (action, subject) in lk else right["shot_id"]
        other = {s for a, s in (rk if side == left["shot_id"] else lk) if a == action}
        notes.append({"action_id": action, "subject_id": subject, "only_in": side,
                      "reason": "subject_mismatch" if other else "no_matching_action"})
    return notes


def _candidate(left: dict[str, Any], a: dict[str, Any], right: dict[str, Any], b: dict[str, Any],
               fps: float, intent: str, min_room: float) -> dict[str, Any] | None:
    ph, m = scoring.phase(a, b, intent)
    if ph is None:
        return None
    values: dict[str, float | None] = {"phase": ph}
    for name, (value, measured) in (("position", scoring.position(a, b)), ("direction", scoring.direction(a, b)),
                                    ("velocity", scoring.velocity(a, b)), ("room", scoring.room(left, a, right, b, fps, min_room)),
                                    ("cut_point", scoring.cut_point(a, b, intent)),
                                    ("framing", scoring.framing(left, right))):
        values[name] = value
        m.update(measured)
    score, weight = scoring.combine(values)
    offset = b["frame"] - a["frame"]
    return {
        "outgoing": {"shot_id": left["shot_id"], "frame": a["frame"], "event_id": a["event_id"]},
        "incoming": {"shot_id": right["shot_id"], "frame": b["frame"], "event_id": b["event_id"]},
        "action_id": a["action_id"], "phase_out": a["phase"], "phase_in": b["phase"],
        "incoming_frame_offset": offset, "offset_seconds": round(offset / fps, 4),
        "metrics": {"phase_match": m["phase_delta"] == 0, **{k: v for k, v in m.items() if k != "phase_delta"},
                    "phase_delta": m["phase_delta"]},
        "components": {k: None if v is None else round(v, 4) for k, v in values.items()},
        "continuity_score": score, "confidence": weight, "grade": scoring.grade(score),
        "diagnostics": scoring.diagnostics(values, m, intent),
        "edit": {"cut_out": {"shot_id": left["shot_id"], "frame": a["frame"]},
                 "cut_in": {"shot_id": right["shot_id"], "frame": b["frame"]},
                 "note": "Cut out of the first shot and into the second at these frames; both frames show the same instant of the action."},
    }


def analyze(payload: dict[str, Any]) -> dict[str, Any]:
    """Return ranked cut candidates for each pair of adjacent shots."""
    request = validate_input(payload)
    fps, shots, options = request["frame_rate"], request["shots"], request["options"]
    intent = options["editorial_intent"]
    min_room = options.get("min_room_s", scoring.DEFAULT_MIN_ROOM_S[intent])
    transitions = []
    for left, right in zip(shots, shots[1:]):
        pairs = []
        for a in left["events"]:
            for b in right["events"]:
                if a["action_id"] != b["action_id"] or a["subject_id"] != b["subject_id"]:
                    continue
                candidate = _candidate(left, a, right, b, fps, intent, min_room)
                if candidate is not None:
                    pairs.append(candidate)
        pairs.sort(key=lambda c: (-c["continuity_score"], c["outgoing"]["frame"], c["incoming"]["frame"]))
        shown = pairs[:options["maximum_candidates"]]
        for rank, item in enumerate(shown, 1):
            item["rank"] = rank
        best = pairs[0]["continuity_score"] if pairs else None
        status = "no_corresponding_action" if not pairs else \
            "candidates_found" if best >= scoring.WORKABLE_AT else "weak_candidates_only"
        transitions.append({"transition": f"{left['shot_id']}->{right['shot_id']}", "candidate_count": len(pairs),
                            "candidates": shown, "status": status, "best_score": best,
                            "unpaired_actions": _unpaired(left, right)})
    recommended = sum(t["status"] == "candidates_found" for t in transitions)
    return {
        "schema_version": SCHEMA_VERSION, "project_id": request["project_id"], "frame_rate": fps,
        "editorial_intent": intent, "analysis_method": "metadata_driven_action_correspondence",
        "video_decoding_performed": False, "transitions": transitions,
        "summary": {"transition_count": len(transitions),
                    "transitions_with_candidates": sum(t["candidate_count"] > 0 for t in transitions),
                    "recommended_cut_count": recommended,
                    "weak_only_count": sum(t["status"] == "weak_candidates_only" for t in transitions),
                    "no_action_count": sum(t["status"] == "no_corresponding_action" for t in transitions)},
        "limitations": list(LIMITATIONS)}
