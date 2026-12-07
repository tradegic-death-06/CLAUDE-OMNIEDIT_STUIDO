"""Input contract for jump-cut analysis."""
from __future__ import annotations

from typing import Any

from .errors import InputError
from .util import choice, integer, num, text, unknown_keys

INTENTS = ("tighten", "time_compress", "stylistic")
AUDIO_STATES = ("pause", "breath", "word_boundary", "mid_word", "music", "noise")
MOTION_STATES = ("still", "moving")
COVERS = ("cutaway", "overlay", "transition", "audio_bridge", "punch_in")
DEFAULT_FRAME = {"fps": 25.0, "width": 1920, "height": 1080}

_TOP_KEYS = {"project", "title", "intent", "frame", "segments", "shots", "duration",
             "frame_rate", "duration_seconds", "schema_version"}
_SEGMENT_KEYS = {"id", "start", "end", "start_seconds", "end_seconds", "duration",
                 "source_id", "source_in", "source_out", "speed", "setup_id",
                 "source_resolution", "applied_scale", "subject", "camera_angle_deg",
                 "audio", "motion", "cover_before", "annotation_confidence", "note"}
_EDGE_KEYS = {"level_db", "room_tone_db", "state", "silence_s"}


def _segments_from(data: dict) -> list:
    """Return the raw segment list; accept the shared Timeline ``shots`` array too."""
    if "segments" in data:
        return data["segments"]
    if "shots" in data:
        from omniedit_common import adapt_shared_timeline
        try:
            return adapt_shared_timeline(data, strict=True)["shots"]
        except ValueError as exc:
            raise InputError(str(exc)) from exc
    raise InputError("input requires a segments array")


def validate_input(data: Any) -> dict[str, Any]:
    """Validate and normalise an analysis request.

    Returns ``project``, ``intent``, ``frame``, ``frame_assumed`` and ``segments``.
    Raises :class:`InputError` for the first contract violation found.
    """
    if not isinstance(data, dict):
        raise InputError("input must be a JSON object")
    unknown_keys(data, _TOP_KEYS, "input")
    project = data.get("project", data.get("title", "Untitled"))
    text(project, "project")
    intent = choice(data.get("intent", "tighten"), "intent", INTENTS)
    frame, assumed = _frame(data.get("frame"))
    raw_segments = _segments_from(data)
    if not isinstance(raw_segments, list) or len(raw_segments) < 2:
        raise InputError("input requires at least two segments")
    if len(raw_segments) > 5000:
        raise InputError("input supports at most 5000 segments per request")
    segments, ids, previous_end = [], set(), None
    for index, raw in enumerate(raw_segments):
        segment = _segment(raw, index, frame["fps"])
        if segment["id"] in ids:
            raise InputError(f"segments[{index}].id duplicates an earlier id")
        ids.add(segment["id"])
        if previous_end is not None and segment["start"] < previous_end - 1e-9:
            raise InputError("segments must be chronological and non-overlapping")
        previous_end = segment["end"]
        segments.append(segment)
    return {"project": project, "intent": intent, "frame": frame,
            "frame_assumed": assumed, "segments": segments}


def _frame(value: Any) -> tuple[dict[str, float], bool]:
    if value is None:
        return dict(DEFAULT_FRAME), True
    if not isinstance(value, dict):
        raise InputError("frame must be an object")
    unknown_keys(value, {"fps", "width", "height"}, "frame")
    frame = dict(DEFAULT_FRAME)
    if "fps" in value:
        frame["fps"] = num(value["fps"], "frame.fps", 1, 240)
    if "width" in value:
        frame["width"] = integer(value["width"], "frame.width", 16, 16384)
    if "height" in value:
        frame["height"] = integer(value["height"], "frame.height", 16, 16384)
    return frame, "fps" not in value


def _segment(raw: Any, index: int, fps: float) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise InputError(f"segments[{index}] must be an object")
    unknown_keys(raw, _SEGMENT_KEYS, f"segments[{index}]")
    sid = raw.get("id")
    if not isinstance(sid, str) or not sid.strip():
        raise InputError(f"segments[{index}].id must be non-empty text")
    start = num(raw.get("start", raw.get("start_seconds")), f"{sid}.start", 0)
    end = num(raw.get("end", raw.get("end_seconds")), f"{sid}.end", 0)
    if end <= start:
        raise InputError(f"{sid}: end must exceed start")
    segment: dict[str, Any] = {"id": sid, "start": start, "end": end, "duration": end - start}
    for key in ("source_id", "setup_id", "note"):
        if key in raw:
            segment[key] = text(raw[key], f"{sid}.{key}")
    speed = num(raw.get("speed", 1.0), f"{sid}.speed", 0, 100, exclusive_lo=True)
    segment["speed"] = speed
    if ("source_in" in raw) != ("source_out" in raw):
        raise InputError(f"{sid}: source_in and source_out must be supplied together")
    if "source_in" in raw:
        s_in = num(raw["source_in"], f"{sid}.source_in", 0)
        s_out = num(raw["source_out"], f"{sid}.source_out", 0)
        if s_out <= s_in:
            raise InputError(f"{sid}: source_out must exceed source_in")
        if "source_id" not in segment:
            raise InputError(f"{sid}: source_in/source_out require source_id")
        tolerance = max(1.0 / fps, 0.002)
        if abs((s_out - s_in) / speed - (end - start)) > tolerance:
            raise InputError(f"{sid}: source range / speed does not match timeline duration")
        segment.update(source_in=s_in, source_out=s_out)
    if "source_resolution" in raw:
        res = raw["source_resolution"]
        if not isinstance(res, dict):
            raise InputError(f"{sid}.source_resolution must be an object")
        unknown_keys(res, {"width", "height"}, f"{sid}.source_resolution")
        segment["source_resolution"] = {
            "width": integer(res.get("width"), f"{sid}.source_resolution.width", 16, 16384),
            "height": integer(res.get("height"), f"{sid}.source_resolution.height", 16, 16384)}
    segment["applied_scale"] = num(raw.get("applied_scale", 1.0), f"{sid}.applied_scale", 1, 8)
    if "subject" in raw:
        segment["subject"] = _subject(raw["subject"], sid)
    if "camera_angle_deg" in raw:
        segment["camera_angle_deg"] = num(raw["camera_angle_deg"], f"{sid}.camera_angle_deg", 0, 360)
        if segment["camera_angle_deg"] == 360:
            segment["camera_angle_deg"] = 0.0
    if "audio" in raw:
        segment["audio"] = _audio(raw["audio"], sid)
    if "motion" in raw:
        segment["motion"] = _motion(raw["motion"], sid)
    if "cover_before" in raw:
        covers = raw["cover_before"]
        if not isinstance(covers, list) or len(set(covers)) != len(covers):
            raise InputError(f"{sid}.cover_before must be a list without duplicates")
        segment["cover_before"] = [choice(c, f"{sid}.cover_before[]", COVERS) for c in covers]
    segment["annotation_confidence"] = num(raw.get("annotation_confidence", 1.0),
                                           f"{sid}.annotation_confidence", 0, 1)
    return segment


def _subject(value: Any, sid: str) -> dict[str, float]:
    if not isinstance(value, dict):
        raise InputError(f"{sid}.subject must be an object")
    unknown_keys(value, {"cx", "cy", "height"}, f"{sid}.subject")
    return {"cx": num(value.get("cx"), f"{sid}.subject.cx", 0, 1),
            "cy": num(value.get("cy"), f"{sid}.subject.cy", 0, 1),
            "height": num(value.get("height"), f"{sid}.subject.height", 0, 2, exclusive_lo=True)}


def _audio(value: Any, sid: str) -> dict[str, dict[str, Any]]:
    if not isinstance(value, dict):
        raise InputError(f"{sid}.audio must be an object")
    unknown_keys(value, {"head", "tail"}, f"{sid}.audio")
    result = {}
    for side, edge in value.items():
        if not isinstance(edge, dict):
            raise InputError(f"{sid}.audio.{side} must be an object")
        unknown_keys(edge, _EDGE_KEYS, f"{sid}.audio.{side}")
        clean: dict[str, Any] = {}
        for key in ("level_db", "room_tone_db"):
            if key in edge:
                clean[key] = num(edge[key], f"{sid}.audio.{side}.{key}", -120, 6)
        if "silence_s" in edge:
            clean["silence_s"] = num(edge["silence_s"], f"{sid}.audio.{side}.silence_s", 0, 600)
        if "state" in edge:
            clean["state"] = choice(edge["state"], f"{sid}.audio.{side}.state", AUDIO_STATES)
        result[side] = clean
    return result


def _motion(value: Any, sid: str) -> dict[str, str]:
    if not isinstance(value, dict):
        raise InputError(f"{sid}.motion must be an object")
    unknown_keys(value, {"head", "tail"}, f"{sid}.motion")
    return {side: choice(state, f"{sid}.motion.{side}", MOTION_STATES) for side, state in value.items()}
