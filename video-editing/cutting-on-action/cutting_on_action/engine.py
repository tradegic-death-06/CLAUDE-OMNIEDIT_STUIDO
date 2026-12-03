"""Deterministic analysis of candidate action-continuity edits.

The engine analyses supplied frame-level observations; it does not decode video.
"""
from __future__ import annotations
from dataclasses import dataclass
from math import hypot
from typing import Any

PHASE_ORDER = {"preparation": 0, "initiation": 1, "movement": 2, "contact": 3,
               "follow_through": 4, "recovery": 5, "completion": 6}

@dataclass(frozen=True)
class Observation:
    event_id: str
    action_id: str
    phase: str
    frame: int
    position: tuple[float, float] | None = None
    motion: tuple[float, float] | None = None
    velocity: float | None = None
    subject_id: str = "subject_1"

@dataclass(frozen=True)
class Shot:
    shot_id: str
    duration_frames: int
    observations: tuple[Observation, ...]

def _vector(value: Any, name: str):
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"{name} must contain exactly two numeric values")
    pair = tuple(float(x) for x in value)
    if any(not (-1e6 < x < 1e6) for x in pair):
        raise ValueError(f"{name} values are out of range")
    return pair

def _parse_shot(raw: dict[str, Any]) -> Shot:
    sid = str(raw["shot_id"])
    duration = int(raw["duration_frames"])
    if duration < 1:
        raise ValueError(f"{sid}: duration_frames must be positive")
    observations = []
    for item in raw.get("action_events", []):
        phase = item["phase"]
        if phase not in PHASE_ORDER:
            raise ValueError(f"Unknown action phase: {phase}")
        frame = int(item["frame"])
        if not 0 <= frame < duration:
            raise ValueError(f"{sid}/{item.get('event_id')}: frame outside shot")
        velocity = item.get("velocity")
        if velocity is not None and not 0 <= float(velocity) <= 1e6:
            raise ValueError("velocity must be between 0 and 1e6")
        observations.append(Observation(
            str(item["event_id"]), str(item.get("action_id", item["event_id"])),
            phase, frame, _vector(item.get("position"), "position"),
            _vector(item.get("motion_vector"), "motion_vector"),
            float(velocity) if velocity is not None else None,
            str(item.get("subject_id", "subject_1"))))
    if not observations:
        raise ValueError(f"{sid}: at least one action event is required")
    return Shot(sid, duration, tuple(observations))

def _distance(a, b):
    return hypot(a[0]-b[0], a[1]-b[1]) if a is not None and b is not None else None

def _similarity(distance, scale):
    return max(0.0, 1.0-distance/scale)

def analyze(payload: dict[str, Any]) -> dict[str, Any]:
    """Return ranked cut candidates for adjacent shots using supplied observations."""
    fps = float(payload.get("frame_rate", 25))
    if not 1 <= fps <= 240:
        raise ValueError("frame_rate must be between 1 and 240")
    shots = [_parse_shot(x) for x in payload.get("shots", [])]
    if len(shots) < 2:
        raise ValueError("At least two shots are required")
    opts = payload.get("analysis_options", {})
    intent = opts.get("editorial_intent", "seamless_continuity")
    if intent not in {"seamless_continuity", "accelerated_action", "dramatic_emphasis"}:
        raise ValueError("Unsupported editorial_intent")
    max_candidates = max(1, min(100, int(opts.get("maximum_candidates", 10))))
    results = []
    for left, right in zip(shots, shots[1:]):
        pairs = []
        for a in left.observations:
            for b in right.observations:
                if a.action_id != b.action_id or a.subject_id != b.subject_id:
                    continue
                phase_match = a.phase == b.phase
                phase_delta = PHASE_ORDER[b.phase] - PHASE_ORDER[a.phase]
                phase_score = 1.0 if phase_match else (0.65 if phase_delta == 1 else 0.0)
                if phase_score == 0:
                    continue
                pos = _distance(a.position, b.position)
                motion = _distance(a.motion, b.motion)
                vel = abs(a.velocity-b.velocity) if a.velocity is not None and b.velocity is not None else None
                ps = _similarity(pos, 0.35) if pos is not None else 0.7
                ms = _similarity(motion, 0.5) if motion is not None else 0.7
                vs = _similarity(vel, 1.0) if vel is not None else 0.7
                score = 100*(0.35*phase_score + 0.25*ps + 0.25*ms + 0.15*vs)
                if intent == "accelerated_action":
                    score = min(100, score + (4 if phase_delta == 1 else 0))
                elif intent == "dramatic_emphasis" and a.phase in {"contact", "follow_through"}:
                    score = min(100, score + 3)
                diagnostics = []
                if not phase_match:
                    diagnostics.append("Cut bridges adjacent action phases; inspect frame-level timing.")
                if pos is not None and pos > 0.35:
                    diagnostics.append("Subject position changes substantially across the cut.")
                if motion is not None and motion > 0.5:
                    diagnostics.append("Motion vector mismatch may create a directional discontinuity.")
                if vel is not None and vel > 1.0:
                    diagnostics.append("Velocity mismatch may create a speed jump.")
                offset = b.frame-a.frame
                pairs.append({
                    "outgoing": {"shot_id": left.shot_id, "frame": a.frame, "event_id": a.event_id},
                    "incoming": {"shot_id": right.shot_id, "frame": b.frame, "event_id": b.event_id},
                    "action_id": a.action_id, "phase_out": a.phase, "phase_in": b.phase,
                    "incoming_frame_offset": offset, "offset_seconds": round(offset/fps, 4),
                    "metrics": {"phase_match": phase_match,
                        "position_distance": round(pos, 5) if pos is not None else None,
                        "motion_distance": round(motion, 5) if motion is not None else None,
                        "velocity_delta": round(vel, 5) if vel is not None else None,
                        "phase_score": round(phase_score, 4), "position_score": round(ps, 4),
                        "motion_score": round(ms, 4), "velocity_score": round(vs, 4)},
                    "continuity_score": round(score, 2), "diagnostics": diagnostics})
        pairs.sort(key=lambda x: (-x["continuity_score"], x["outgoing"]["frame"], x["incoming"]["frame"]))
        for rank, item in enumerate(pairs[:max_candidates], 1):
            item["rank"] = rank
        results.append({"transition": f"{left.shot_id}->{right.shot_id}",
            "candidate_count": len(pairs), "candidates": pairs[:max_candidates],
            "status": "candidates_found" if pairs else "no_corresponding_action"})
    return {"project_id": payload.get("project_id", "untitled"), "frame_rate": fps,
        "editorial_intent": intent, "analysis_method": "metadata_driven_action_correspondence",
        "video_decoding_performed": False, "transitions": results,
        "summary": {"transition_count": len(results),
            "transitions_with_candidates": sum(r["candidate_count"] > 0 for r in results),
            "recommended_cut_count": sum(bool(r["candidates"]) for r in results)}}
