"""Input contract for cutting-on-action analysis."""
from __future__ import annotations

from typing import Any

from .errors import InputError
from .util import choice, integer, num, text, unknown_keys

PHASES = ("preparation", "initiation", "movement", "contact", "follow_through", "recovery", "completion")
PHASE_ORDER = {name: i for i, name in enumerate(PHASES)}
INTENTS = ("seamless_continuity", "accelerated_action", "dramatic_emphasis")
SHOT_SIZES = ("extreme_wide", "wide", "medium_wide", "medium", "medium_close", "close", "extreme_close")
MAX_SHOTS = 500
MAX_EVENTS = 200

_TOP = {"project_id", "frame_rate", "shots", "analysis_options"}
_SHOT = {"shot_id", "duration_frames", "action_events", "shot_size", "camera_angle_deg"}
_EVENT = {"event_id", "action_id", "subject_id", "phase", "frame", "position", "motion_vector", "velocity"}
_OPTIONS = {"editorial_intent", "maximum_candidates", "min_room_s"}


def _vector(value: Any, name: str, limit: float) -> tuple[float, float] | None:
    if value is None:
        return None
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise InputError(f"{name} must contain exactly two numbers")
    return (num(value[0], f"{name}[0]", -limit, limit), num(value[1], f"{name}[1]", -limit, limit))


def validate_input(data: Any) -> dict[str, Any]:
    """Validate a request and return normalised ``project_id``, ``frame_rate``, ``shots`` and ``options``."""
    if not isinstance(data, dict):
        raise InputError("input must be a JSON object")
    unknown_keys(data, _TOP, "input")
    project_id = text(data.get("project_id", "untitled"), "project_id")
    fps = num(data.get("frame_rate", 25), "frame_rate", 1, 240)
    raw_shots = data.get("shots")
    if not isinstance(raw_shots, list) or len(raw_shots) < 2:
        raise InputError("at least two shots are required")
    if len(raw_shots) > MAX_SHOTS:
        raise InputError(f"at most {MAX_SHOTS} shots are supported")
    shots, ids = [], set()
    for index, raw in enumerate(raw_shots):
        shot = _shot(raw, index)
        if shot["shot_id"] in ids:
            raise InputError(f"shots[{index}].shot_id duplicates an earlier shot")
        ids.add(shot["shot_id"])
        shots.append(shot)
    options = data.get("analysis_options", {})
    if not isinstance(options, dict):
        raise InputError("analysis_options must be an object")
    unknown_keys(options, _OPTIONS, "analysis_options")
    clean = {"editorial_intent": choice(options.get("editorial_intent", "seamless_continuity"),
                                        "editorial_intent", INTENTS),
             "maximum_candidates": integer(options.get("maximum_candidates", 10), "maximum_candidates", 1, 100)}
    if "min_room_s" in options:
        clean["min_room_s"] = num(options["min_room_s"], "min_room_s", 0, 10)
    return {"project_id": project_id, "frame_rate": fps, "shots": shots, "options": clean}


def _shot(raw: Any, index: int) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise InputError(f"shots[{index}] must be an object")
    unknown_keys(raw, _SHOT, f"shots[{index}]")
    sid = text(raw.get("shot_id"), f"shots[{index}].shot_id")
    duration = integer(raw.get("duration_frames"), f"{sid}.duration_frames", 1, 10_000_000)
    events_raw = raw.get("action_events")
    if not isinstance(events_raw, list) or not events_raw:
        raise InputError(f"{sid}: at least one action event is required")
    if len(events_raw) > MAX_EVENTS:
        raise InputError(f"{sid}: at most {MAX_EVENTS} action events are supported")
    shot: dict[str, Any] = {"shot_id": sid, "duration_frames": duration, "events": []}
    if "shot_size" in raw:
        shot["shot_size"] = choice(raw["shot_size"], f"{sid}.shot_size", SHOT_SIZES)
    if "camera_angle_deg" in raw:
        shot["camera_angle_deg"] = num(raw["camera_angle_deg"], f"{sid}.camera_angle_deg", 0, 360) % 360
    seen = set()
    for i, item in enumerate(events_raw):
        if not isinstance(item, dict):
            raise InputError(f"{sid}.action_events[{i}] must be an object")
        unknown_keys(item, _EVENT, f"{sid}.action_events[{i}]")
        eid = text(item.get("event_id"), f"{sid}.action_events[{i}].event_id")
        if eid in seen:
            raise InputError(f"{sid}: event_id {eid!r} is used twice")
        seen.add(eid)
        frame = integer(item.get("frame"), f"{sid}/{eid}.frame", 0, 10_000_000)
        if frame >= duration:
            raise InputError(f"{sid}/{eid}: frame {frame} is outside the shot ({duration} frames)")
        event = {"event_id": eid, "action_id": text(item.get("action_id", eid), f"{sid}/{eid}.action_id"),
                 "subject_id": text(item.get("subject_id", "subject_1"), f"{sid}/{eid}.subject_id"),
                 "phase": choice(item.get("phase"), f"{sid}/{eid}.phase", PHASES), "frame": frame,
                 "position": _vector(item.get("position"), f"{sid}/{eid}.position", 1e6),
                 "motion": _vector(item.get("motion_vector"), f"{sid}/{eid}.motion_vector", 1e6),
                 "velocity": None}
        if item.get("velocity") is not None:
            event["velocity"] = num(item["velocity"], f"{sid}/{eid}.velocity", 0, 1e6)
        shot["events"].append(event)
    return shot
