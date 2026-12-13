"""Input contract for multicam analysis."""
from __future__ import annotations

from typing import Any

from .errors import InputError
from .util import choice, integer, num, text, unknown_keys

INTENTS = ("conversation", "performance", "presentation")
SHOT_SIZES = ("extreme_wide", "wide", "medium_wide", "medium", "medium_close", "close", "extreme_close")
AXIS_SIDES = ("A", "B", "N")
LOOKS = ("left", "right", "camera")
SYNC_METHODS = ("timecode", "waveform", "clap", "manual")
COVERS = ("reaction", "audio_bridge", "graded", "sync_checked", "cutaway")
DEFAULT_FRAME = {"fps": 25.0, "width": 1920, "height": 1080}
MAX_SEGMENTS = 5000
MAX_ANGLES = 64

_TOP_KEYS = {"project", "title", "intent", "frame", "frame_rate", "angles", "speech", "segments",
             "schema_version"}
_ANGLE_KEYS = {"id", "label", "shot_size", "subjects", "primary_subject", "axis_side",
               "camera_angle_deg", "look", "sync", "available", "color", "audio",
               "annotation_confidence", "note"}
_SEGMENT_KEYS = {"id", "angle", "start", "end", "covers", "audio_source", "note"}


def validate_input(data: Any) -> dict[str, Any]:
    """Validate and normalise an analysis request.

    Returns ``project``, ``intent``, ``frame``, ``frame_assumed``, ``angles`` (a dict
    keyed by id, in input order), ``speech`` and ``segments``. Raises
    :class:`InputError` for the first contract violation found.
    """
    if not isinstance(data, dict):
        raise InputError("input must be a JSON object")
    unknown_keys(data, _TOP_KEYS, "input")
    project = data.get("project", data.get("title", "Untitled"))
    text(project, "project")
    intent = choice(data.get("intent", "conversation"), "intent", INTENTS)
    frame, assumed = _frame(data.get("frame"), data.get("frame_rate"))
    raw_angles = data.get("angles")
    if not isinstance(raw_angles, list) or len(raw_angles) < 2:
        raise InputError("input requires at least two angles")
    if len(raw_angles) > MAX_ANGLES:
        raise InputError(f"input supports at most {MAX_ANGLES} angles")
    angles: dict[str, dict[str, Any]] = {}
    for index, raw in enumerate(raw_angles):
        angle = _angle(raw, index)
        if angle["id"] in angles:
            raise InputError(f"angles[{index}].id duplicates an earlier id")
        angles[angle["id"]] = angle
    raw_segments = data.get("segments")
    if not isinstance(raw_segments, list) or len(raw_segments) < 2:
        raise InputError("input requires at least two segments")
    if len(raw_segments) > MAX_SEGMENTS:
        raise InputError(f"input supports at most {MAX_SEGMENTS} segments per request")
    segments, ids, previous_end = [], set(), None
    for index, raw in enumerate(raw_segments):
        segment = _segment(raw, index, angles)
        if segment["id"] in ids:
            raise InputError(f"segments[{index}].id duplicates an earlier id")
        ids.add(segment["id"])
        if previous_end is not None and segment["start"] < previous_end - 1e-9:
            raise InputError("segments must be chronological and non-overlapping")
        previous_end = segment["end"]
        segments.append(segment)
    speech = _speech(data.get("speech"))
    return {"project": project, "intent": intent, "frame": frame, "frame_assumed": assumed,
            "angles": angles, "speech": speech, "segments": segments}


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


def _id(value: Any, name: str) -> str:
    return text(value, name)


def _angle(raw: Any, index: int) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise InputError(f"angles[{index}] must be an object")
    unknown_keys(raw, _ANGLE_KEYS, f"angles[{index}]")
    aid = _id(raw.get("id"), f"angles[{index}].id")
    angle: dict[str, Any] = {"id": aid}
    for key in ("label", "note"):
        if key in raw:
            angle[key] = text(raw[key], f"{aid}.{key}")
    if "shot_size" in raw:
        angle["shot_size"] = choice(raw["shot_size"], f"{aid}.shot_size", SHOT_SIZES)
    subjects = raw.get("subjects", [])
    if not isinstance(subjects, list) or len(subjects) > 64:
        raise InputError(f"{aid}.subjects must be a list of at most 64 ids")
    angle["subjects"] = [text(s, f"{aid}.subjects[]") for s in subjects]
    if len(set(angle["subjects"])) != len(angle["subjects"]):
        raise InputError(f"{aid}.subjects must not contain duplicates")
    if "primary_subject" in raw:
        primary = text(raw["primary_subject"], f"{aid}.primary_subject")
        if primary not in angle["subjects"]:
            raise InputError(f"{aid}.primary_subject must be listed in subjects")
        angle["primary_subject"] = primary
    elif angle["subjects"]:
        angle["primary_subject"] = angle["subjects"][0]
    if "axis_side" in raw:
        angle["axis_side"] = choice(raw["axis_side"], f"{aid}.axis_side", AXIS_SIDES)
    if "camera_angle_deg" in raw:
        angle["camera_angle_deg"] = num(raw["camera_angle_deg"], f"{aid}.camera_angle_deg", 0, 360) % 360
    if "look" in raw:
        angle["look"] = choice(raw["look"], f"{aid}.look", LOOKS)
    if "sync" in raw:
        angle["sync"] = _sync(raw["sync"], aid)
    if "available" in raw:
        angle["available"] = _ranges(raw["available"], aid)
    if "color" in raw:
        angle["color"] = _color(raw["color"], aid)
    if "audio" in raw:
        angle["audio"] = _audio(raw["audio"], aid)
    angle["annotation_confidence"] = num(raw.get("annotation_confidence", 1.0),
                                         f"{aid}.annotation_confidence", 0, 1)
    return angle


def _sync(value: Any, aid: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InputError(f"{aid}.sync must be an object")
    unknown_keys(value, {"method", "uncertainty_ms", "drift_ppm", "reference_time_s"}, f"{aid}.sync")
    sync: dict[str, Any] = {"method": choice(value.get("method"), f"{aid}.sync.method", SYNC_METHODS)}
    if "uncertainty_ms" in value:
        sync["uncertainty_ms"] = num(value["uncertainty_ms"], f"{aid}.sync.uncertainty_ms", 0, 60000)
    sync["drift_ppm"] = num(value.get("drift_ppm", 0.0), f"{aid}.sync.drift_ppm", 0, 10000)
    sync["reference_time_s"] = num(value.get("reference_time_s", 0.0), f"{aid}.sync.reference_time_s", 0)
    return sync


def _ranges(value: Any, aid: str) -> list[tuple[float, float]]:
    if not isinstance(value, list) or not value or len(value) > 1000:
        raise InputError(f"{aid}.available must be a non-empty list of {{start, end}} ranges")
    ranges: list[tuple[float, float]] = []
    for i, item in enumerate(value):
        if not isinstance(item, dict):
            raise InputError(f"{aid}.available[{i}] must be an object")
        unknown_keys(item, {"start", "end"}, f"{aid}.available[{i}]")
        start = num(item.get("start"), f"{aid}.available[{i}].start", 0)
        end = num(item.get("end"), f"{aid}.available[{i}].end", 0)
        if end <= start:
            raise InputError(f"{aid}.available[{i}]: end must exceed start")
        if ranges and start < ranges[-1][1] - 1e-9:
            raise InputError(f"{aid}.available ranges must be sorted and non-overlapping")
        ranges.append((start, end))
    return ranges


def _color(value: Any, aid: str) -> dict[str, Any]:
    if not isinstance(value, dict) or not value:
        raise InputError(f"{aid}.color must be a non-empty object")
    unknown_keys(value, {"temp_k", "exposure_ev", "color_space"}, f"{aid}.color")
    clean: dict[str, Any] = {}
    if "temp_k" in value:
        clean["temp_k"] = num(value["temp_k"], f"{aid}.color.temp_k", 1000, 20000)
    if "exposure_ev" in value:
        clean["exposure_ev"] = num(value["exposure_ev"], f"{aid}.color.exposure_ev", -10, 10)
    if "color_space" in value:
        clean["color_space"] = text(value["color_space"], f"{aid}.color.color_space")
    return clean


def _audio(value: Any, aid: str) -> dict[str, Any]:
    if not isinstance(value, dict) or not value:
        raise InputError(f"{aid}.audio must be a non-empty object")
    unknown_keys(value, {"room_tone_db", "source_id"}, f"{aid}.audio")
    clean: dict[str, Any] = {}
    if "room_tone_db" in value:
        clean["room_tone_db"] = num(value["room_tone_db"], f"{aid}.audio.room_tone_db", -120, 6)
    if "source_id" in value:
        clean["source_id"] = text(value["source_id"], f"{aid}.audio.source_id")
    return clean


def _segment(raw: Any, index: int, angles: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise InputError(f"segments[{index}] must be an object")
    unknown_keys(raw, _SEGMENT_KEYS, f"segments[{index}]")
    sid = _id(raw.get("id"), f"segments[{index}].id")
    angle = text(raw.get("angle"), f"{sid}.angle")
    if angle not in angles:
        raise InputError(f"{sid}.angle {angle!r} is not a declared angle")
    start = num(raw.get("start"), f"{sid}.start", 0)
    end = num(raw.get("end"), f"{sid}.end", 0)
    if end <= start:
        raise InputError(f"{sid}: end must exceed start")
    segment: dict[str, Any] = {"id": sid, "angle": angle, "start": start, "end": end,
                               "duration": end - start}
    if "audio_source" in raw:
        segment["audio_source"] = text(raw["audio_source"], f"{sid}.audio_source")
    if "note" in raw:
        segment["note"] = text(raw["note"], f"{sid}.note")
    covers = raw.get("covers", [])
    if not isinstance(covers, list) or len(set(map(str, covers))) != len(covers):
        raise InputError(f"{sid}.covers must be a list without duplicates")
    segment["covers"] = [choice(c, f"{sid}.covers[]", COVERS) for c in covers]
    return segment


def _speech(value: Any) -> list[dict[str, Any]] | None:
    if value is None:
        return None
    if not isinstance(value, list) or len(value) > 20000:
        raise InputError("speech must be a list of at most 20000 intervals")
    intervals = []
    for i, item in enumerate(value):
        if not isinstance(item, dict):
            raise InputError(f"speech[{i}] must be an object")
        unknown_keys(item, {"start", "end", "speaker_id"}, f"speech[{i}]")
        start = num(item.get("start"), f"speech[{i}].start", 0)
        end = num(item.get("end"), f"speech[{i}].end", 0)
        if end <= start:
            raise InputError(f"speech[{i}]: end must exceed start")
        intervals.append({"start": start, "end": end,
                          "speaker_id": text(item.get("speaker_id"), f"speech[{i}].speaker_id")})
    return sorted(intervals, key=lambda s: (s["start"], s["end"]))
