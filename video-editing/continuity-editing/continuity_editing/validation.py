"""Input contract for continuity analysis."""
from __future__ import annotations

from typing import Any

from .errors import InputError
from .util import choice, integer, num, text, unknown_keys

INTENTS = ("dialogue", "action", "montage")
SHOT_SIZES = ("extreme_wide", "wide", "medium_wide", "medium", "medium_close", "close", "extreme_close")
AXIS_SIDES = ("A", "B")
DIRECTIONS = ("left", "right", "toward", "away", "static")
EYE_DIRECTIONS = ("left", "right", "up", "down", "camera")
TIMES_OF_DAY = ("dawn", "morning", "noon", "afternoon", "golden_hour", "dusk", "night")
COVERS = ("neutral_shot", "camera_move", "cutaway", "sound_bridge", "time_transition")
DEFAULT_FRAME = {"fps": 25.0, "width": 1920, "height": 1080}

_TOP_KEYS = {"project", "title", "intent", "frame", "shots", "duration", "frame_rate",
             "duration_seconds", "schema_version"}
_SHOT_KEYS = {"id", "start", "end", "start_seconds", "end_seconds", "duration", "scene_id",
              "shot_size", "subject_id", "axis_side", "camera_angle_deg", "screen_x",
              "screen_direction", "eyeline", "reverse_shot", "action", "props", "critical_props",
              "wardrobe", "lighting", "time_of_day", "sound", "covers", "annotation_confidence",
              "note"}


def _shots_from(data: dict) -> list:
    """Return the raw shot list; the shared Timeline field aliases are mapped first."""
    if "shots" not in data:
        raise InputError("input requires a shots array")
    from omniedit_common import adapt_shared_timeline
    try:
        return adapt_shared_timeline(data, strict=True)["shots"]
    except ValueError as exc:
        raise InputError(str(exc)) from exc


def validate_input(data: Any) -> dict[str, Any]:
    """Validate and normalise an analysis request.

    Returns ``project``, ``intent``, ``frame``, ``frame_assumed`` and ``shots``.
    Raises :class:`InputError` for the first contract violation found.
    """
    if not isinstance(data, dict):
        raise InputError("input must be a JSON object")
    unknown_keys(data, _TOP_KEYS, "input")
    project = data.get("project", data.get("title", "Untitled"))
    text(project, "project")
    intent = choice(data.get("intent", "dialogue"), "intent", INTENTS)
    frame, assumed = _frame(data.get("frame"), data.get("frame_rate"))
    raw_shots = _shots_from(data)
    if not isinstance(raw_shots, list) or len(raw_shots) < 2:
        raise InputError("input requires at least two shots")
    if len(raw_shots) > 5000:
        raise InputError("input supports at most 5000 shots per request")
    shots, ids, previous_end = [], set(), None
    for index, raw in enumerate(raw_shots):
        shot = _shot(raw, index)
        if shot["id"] in ids:
            raise InputError(f"shots[{index}].id duplicates an earlier id")
        ids.add(shot["id"])
        if previous_end is not None and shot["start"] < previous_end - 1e-9:
            raise InputError("shots must be chronological and non-overlapping")
        previous_end = shot["end"]
        shots.append(shot)
    return {"project": project, "intent": intent, "frame": frame, "frame_assumed": assumed,
            "shots": shots}


def _frame(value: Any, frame_rate: Any) -> tuple[dict[str, float], bool]:
    frame = dict(DEFAULT_FRAME)
    assumed = True
    if frame_rate is not None:
        frame["fps"] = num(frame_rate, "frame_rate", 1, 240)
        assumed = False
    if value is None:
        return frame, assumed
    if not isinstance(value, dict):
        raise InputError("frame must be an object")
    unknown_keys(value, {"fps", "width", "height"}, "frame")
    if "fps" in value:
        frame["fps"] = num(value["fps"], "frame.fps", 1, 240)
        assumed = False
    if "width" in value:
        frame["width"] = integer(value["width"], "frame.width", 16, 16384)
    if "height" in value:
        frame["height"] = integer(value["height"], "frame.height", 16, 16384)
    return frame, assumed


def _shot(raw: Any, index: int) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise InputError(f"shots[{index}] must be an object")
    unknown_keys(raw, _SHOT_KEYS, f"shots[{index}]")
    sid = raw.get("id")
    if not isinstance(sid, str) or not sid.strip():
        raise InputError(f"shots[{index}].id must be non-empty text")
    start = num(raw.get("start", raw.get("start_seconds")), f"{sid}.start", 0)
    end = num(raw.get("end", raw.get("end_seconds")), f"{sid}.end", 0)
    if end <= start:
        raise InputError(f"{sid}: end must exceed start")
    shot: dict[str, Any] = {"id": sid, "start": start, "end": end, "duration": end - start,
                            "scene_id": text(raw.get("scene_id", "scene-1"), f"{sid}.scene_id")}
    for key in ("subject_id", "note"):
        if key in raw:
            shot[key] = text(raw[key], f"{sid}.{key}")
    if "shot_size" in raw:
        shot["shot_size"] = choice(raw["shot_size"], f"{sid}.shot_size", SHOT_SIZES)
    if "axis_side" in raw:
        shot["axis_side"] = choice(raw["axis_side"], f"{sid}.axis_side", AXIS_SIDES)
    if "camera_angle_deg" in raw:
        shot["camera_angle_deg"] = num(raw["camera_angle_deg"], f"{sid}.camera_angle_deg", 0, 360) % 360
    if "screen_x" in raw:
        shot["screen_x"] = num(raw["screen_x"], f"{sid}.screen_x", 0, 1)
    if "screen_direction" in raw:
        shot["screen_direction"] = _edges(raw["screen_direction"], sid, "screen_direction", DIRECTIONS)
    if "eyeline" in raw:
        shot["eyeline"] = _eyeline(raw["eyeline"], sid)
    if "reverse_shot" in raw:
        if not isinstance(raw["reverse_shot"], bool):
            raise InputError(f"{sid}.reverse_shot must be true or false")
        shot["reverse_shot"] = raw["reverse_shot"]
    if "action" in raw:
        shot["action"] = _action(raw["action"], sid)
    for key in ("props", "wardrobe"):
        if key in raw:
            shot[key] = _states(raw[key], sid, key)
    if "critical_props" in raw:
        crit = raw["critical_props"]
        if not isinstance(crit, list) or len(set(map(str, crit))) != len(crit):
            raise InputError(f"{sid}.critical_props must be a list without duplicates")
        shot["critical_props"] = [text(c, f"{sid}.critical_props[]") for c in crit]
    if "lighting" in raw:
        shot["lighting"] = _lighting(raw["lighting"], sid)
    if "time_of_day" in raw:
        shot["time_of_day"] = choice(raw["time_of_day"], f"{sid}.time_of_day", TIMES_OF_DAY)
    if "sound" in raw:
        shot["sound"] = _sound(raw["sound"], sid)
    if "covers" in raw:
        covers = raw["covers"]
        if not isinstance(covers, list) or len(set(map(str, covers))) != len(covers):
            raise InputError(f"{sid}.covers must be a list without duplicates")
        shot["covers"] = [choice(c, f"{sid}.covers[]", COVERS) for c in covers]
    shot["annotation_confidence"] = num(raw.get("annotation_confidence", 1.0),
                                        f"{sid}.annotation_confidence", 0, 1)
    return shot


def _edges(value: Any, sid: str, name: str, allowed: tuple[str, ...]) -> dict[str, str]:
    if not isinstance(value, dict):
        raise InputError(f"{sid}.{name} must be an object")
    unknown_keys(value, {"head", "tail"}, f"{sid}.{name}")
    return {side: choice(state, f"{sid}.{name}.{side}", allowed) for side, state in value.items()}


def _eyeline(value: Any, sid: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InputError(f"{sid}.eyeline must be an object")
    unknown_keys(value, {"direction", "elevation_deg"}, f"{sid}.eyeline")
    clean: dict[str, Any] = {}
    if "direction" in value:
        clean["direction"] = choice(value["direction"], f"{sid}.eyeline.direction", EYE_DIRECTIONS)
    if "elevation_deg" in value:
        clean["elevation_deg"] = num(value["elevation_deg"], f"{sid}.eyeline.elevation_deg", -90, 90)
    return clean


def _action(value: Any, sid: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InputError(f"{sid}.action must be an object")
    unknown_keys(value, {"id", "phase_start", "phase_end", "duration_s"}, f"{sid}.action")
    action = {"id": text(value.get("id"), f"{sid}.action.id"),
              "phase_start": num(value.get("phase_start"), f"{sid}.action.phase_start", 0, 1),
              "phase_end": num(value.get("phase_end"), f"{sid}.action.phase_end", 0, 1)}
    if action["phase_end"] < action["phase_start"]:
        raise InputError(f"{sid}.action: phase_end must not precede phase_start")
    if "duration_s" in value:
        action["duration_s"] = num(value["duration_s"], f"{sid}.action.duration_s", 0, 3600,
                                   exclusive_lo=True)
    return action


def _states(value: Any, sid: str, name: str) -> dict[str, str]:
    if not isinstance(value, dict) or not value:
        raise InputError(f"{sid}.{name} must be a non-empty object of item -> state")
    if len(value) > 64:
        raise InputError(f"{sid}.{name} supports at most 64 items")
    return {text(k, f"{sid}.{name} key"): text(v, f"{sid}.{name}.{k}") for k, v in value.items()}


def _lighting(value: Any, sid: str) -> dict[str, float]:
    if not isinstance(value, dict):
        raise InputError(f"{sid}.lighting must be an object")
    unknown_keys(value, {"color_temp_k", "key_azimuth_deg", "exposure_ev"}, f"{sid}.lighting")
    bounds = {"color_temp_k": (1000, 20000), "key_azimuth_deg": (0, 360), "exposure_ev": (-10, 10)}
    return {k: num(v, f"{sid}.lighting.{k}", *bounds[k]) for k, v in value.items()}


def _sound(value: Any, sid: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InputError(f"{sid}.sound must be an object")
    unknown_keys(value, {"room_tone_db", "ambience_id", "music_id"}, f"{sid}.sound")
    clean: dict[str, Any] = {}
    if "room_tone_db" in value:
        clean["room_tone_db"] = num(value["room_tone_db"], f"{sid}.sound.room_tone_db", -120, 6)
    for key in ("ambience_id", "music_id"):
        if key in value:
            clean[key] = text(value[key], f"{sid}.sound.{key}")
    return clean
