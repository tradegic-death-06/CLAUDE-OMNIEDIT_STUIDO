"""Compile EDL 1.1 into a fail-closed, deterministic FFmpeg render plan."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .errors import PlanError

_TRANSITIONS = {
    "dissolve": "fade", "crossfade": "fade", "fade": "fade",
    "dip_to_black": "fadeblack", "dip_to_white": "fadewhite",
    "wipe": "wipeleft", "match_cut": None,
}
_CLIP_KEYS = {
    "id", "source_id", "source_in_seconds", "source_out_seconds",
    "timeline_start_seconds", "track", "media_kind", "role",
    "editorial_intent", "rationale", "evidence_refs", "speed",
    "transform", "audio", "regions", "text",
}
_TRANSFORM_KEYS = {"crop", "zoom", "position", "rotation_degrees", "keyframes"}
_AUDIO_KEYS = {"gain_db", "fade_in_seconds", "fade_out_seconds",
               "replace_source_id", "replace_source_in_seconds"}
_TEXT_KEYS = {"content", "font_file", "font_size", "color", "position", "background"}
_REGION_KEYS = {"operation", "x", "y", "width", "height", "start_seconds", "end_seconds"}
_TITLE_KEYS = {"id", "timeline_start_seconds", "duration_seconds", "text", "style", "track"}


def _number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise PlanError(f"{label} must be a finite number")
    return float(value)


def _safe_file(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PlanError(f"{label} must be a non-empty file path")
    path = Path(value).expanduser().resolve()
    if not path.is_file():
        raise PlanError(f"{label} does not exist: {path}")
    return str(path)


def _speed_segments(clip: dict[str, Any], fps: float) -> list[dict[str, float]]:
    source_in = _number(clip.get("source_in_seconds"), "source_in_seconds")
    source_out = _number(clip.get("source_out_seconds"), "source_out_seconds")
    span = source_out - source_in
    speed = clip.get("speed", 1.0)
    if isinstance(speed, (int, float)) and not isinstance(speed, bool):
        value = _number(speed, "speed")
        if value <= 0:
            raise PlanError("speed must be greater than zero")
        return [{"source_start": source_in, "source_end": source_out,
                 "speed": value, "duration_seconds": span / value}]
    if not isinstance(speed, dict) or speed.get("mode") != "ramp":
        raise PlanError("speed must be a positive number or a supported ramp")
    keys = speed.get("keyframes")
    if not isinstance(keys, list) or len(keys) < 2:
        raise PlanError("speed ramp requires at least two keyframes")
    points = []
    previous = -1.0
    for item in keys:
        if not isinstance(item, dict):
            raise PlanError("speed ramp keyframes must be objects")
        t = _number(item.get("time_seconds"), "speed keyframe time")
        v = _number(item.get("speed"), "speed keyframe value")
        if t < 0 or t <= previous or t > span or v <= 0:
            raise PlanError("speed ramp keyframes must be increasing, in range and positive")
        points.append((t, v))
        previous = t

    def value_at(t: float) -> float:
        if t <= points[0][0]:
            return points[0][1]
        if t >= points[-1][0]:
            return points[-1][1]
        for (ta, va), (tb, vb) in zip(points, points[1:]):
            if ta <= t <= tb:
                return va + (vb - va) * ((t - ta) / (tb - ta))
        return points[-1][1]

    boundaries = [0.0] + [p[0] for p in points if 0 < p[0] < span] + [span]
    ideal_segments = []
    for left, right in zip(boundaries, boundaries[1:]):
        count = max(1, math.ceil((right - left) / 0.25))
        for i in range(count):
            a = left + (right - left) * i / count
            b = left + (right - left) * (i + 1) / count
            va, vb = value_at(a), value_at(b)
            if abs(vb - va) < 1e-9:
                ideal_duration = (b - a) / va
            else:
                ideal_duration = (b - a) * math.log(vb / va) / (vb - va)
            ideal_segments.append((a, b, ideal_duration))
    # Quantize cumulative segment boundaries, not each segment independently.
    # This prevents frame-rounding drift at every concat boundary while keeping
    # the audio atempo ratio identical to the corresponding video segment duration.
    ideal_total = sum(item[2] for item in ideal_segments)
    total_frames = max(1, round(ideal_total * fps))
    cumulative = 0.0
    previous_frames = 0
    segments = []
    for a, b, ideal_duration in ideal_segments:
        cumulative += ideal_duration
        boundary_frames = round(cumulative / ideal_total * total_frames)
        frames = boundary_frames - previous_frames
        if frames < 1:
            raise PlanError("Speed ramp contains more segments than available output frames")
        output_duration = frames / fps
        segments.append({"source_start": source_in + a, "source_end": source_in + b,
                         "speed": (b - a) / output_duration,
                         "duration_seconds": output_duration})
        previous_frames = boundary_frames
    return segments


def _validate_rect(rect: Any, label: str) -> dict[str, float]:
    if not isinstance(rect, dict):
        raise PlanError(f"{label} must be an object")
    values = {key: _number(rect.get(key), f"{label}.{key}") for key in ("x", "y", "width", "height")}
    if (values["x"] < 0 or values["y"] < 0 or values["width"] <= 0 or values["height"] <= 0
            or values["x"] + values["width"] > 1 or values["y"] + values["height"] > 1):
        raise PlanError(f"{label} rectangle must fit within normalized [0,1] bounds")
    return values


def _validate_transform(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) - _TRANSFORM_KEYS:
        raise PlanError("transform contains an unsupported field or is not an object")
    result: dict[str, Any] = {}
    if "crop" in value:
        result["crop"] = _validate_rect(value["crop"], "transform.crop")
    if "zoom" in value:
        result["zoom"] = _number(value["zoom"], "transform.zoom")
        if result["zoom"] <= 0:
            raise PlanError("transform.zoom must be positive")
    if "position" in value:
        pos = value["position"]
        if not isinstance(pos, dict) or set(pos) - {"x", "y"}:
            raise PlanError("transform.position requires x and y")
        result["position"] = {"x": _number(pos.get("x"), "position.x"),
                              "y": _number(pos.get("y"), "position.y")}
    if "rotation_degrees" in value:
        result["rotation_degrees"] = _number(value["rotation_degrees"], "rotation_degrees")
    if "keyframes" in value:
        frames = value["keyframes"]
        if not isinstance(frames, list) or not frames:
            raise PlanError("transform.keyframes must be a non-empty array")
        normalized = []
        last = -1.0
        for frame in frames:
            if not isinstance(frame, dict) or set(frame) - {"time_seconds", "zoom", "position", "rotation_degrees", "crop"}:
                raise PlanError("transform keyframe contains unsupported fields")
            t = _number(frame.get("time_seconds"), "transform keyframe time")
            if t < 0 or t <= last:
                raise PlanError("transform keyframe times must be strictly increasing")
            item = {"time_seconds": t}
            if "crop" in frame:
                item["crop"] = _validate_rect(frame["crop"], "keyframe.crop")
            if "zoom" in frame:
                item["zoom"] = _number(frame["zoom"], "keyframe.zoom")
                if item["zoom"] <= 0:
                    raise PlanError("keyframe zoom must be positive")
            if "rotation_degrees" in frame:
                item["rotation_degrees"] = _number(frame["rotation_degrees"], "keyframe.rotation_degrees")
            if "position" in frame:
                p = frame["position"]
                if not isinstance(p, dict) or set(p) - {"x", "y"}:
                    raise PlanError("keyframe position requires x and y")
                item["position"] = {"x": _number(p.get("x"), "keyframe.position.x"),
                                    "y": _number(p.get("y"), "keyframe.position.y")}
            normalized.append(item)
            last = t
        result["keyframes"] = normalized
    return result


def _validate_text(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) - _TEXT_KEYS:
        raise PlanError(f"{label} must be a text object with supported fields")
    content = value.get("content")
    if not isinstance(content, str) or not content.strip():
        raise PlanError(f"{label}.content must be non-empty")
    font_file = _safe_file(value.get("font_file"), f"{label}.font_file")
    result = {"content": content, "font_file": font_file,
              "font_size": _number(value.get("font_size", 48), f"{label}.font_size"),
              "color": value.get("color", "white"),
              "background": value.get("background")}
    pos = value.get("position", {"x": 0.5, "y": 0.5})
    if not isinstance(pos, dict) or set(pos) - {"x", "y"}:
        raise PlanError(f"{label}.position requires x and y")
    result["position"] = {"x": _number(pos.get("x"), f"{label}.position.x"),
                          "y": _number(pos.get("y"), f"{label}.position.y")}
    if (result["font_size"] <= 0 or not isinstance(result["color"], str)
            or (result["background"] is not None and not isinstance(result["background"], str))):
        raise PlanError(f"{label} font_size/color/background is invalid")
    return result


def feature_matrix() -> list[dict[str, str]]:
    """Authoritative renderer capability matrix used to generate README content."""
    return [
        {"feature": "Hard cuts and embedded clip audio", "status": "supported"},
        {"feature": "Crossfade / dip / fade transitions (video and audio)", "status": "supported"},
        {"feature": "Constant speed and speed ramps (pitch-preserving audio)", "status": "supported"},
        {"feature": "Crop / zoom / position / rotation keyframes", "status": "supported"},
        {"feature": "Audio gain, fades and replacement source", "status": "supported"},
        {"feature": "Rectangular delogo / inpaint", "status": "supported"},
        {"feature": "Text and title clips with explicit font files", "status": "supported"},
        {"feature": "Separate audio tracks, stills and graphic compositing", "status": "rejected"},
    ]


def feature_matrix_markdown() -> str:
    rows = ["| Feature | Renderer status |", "|---|---|"]
    rows.extend(f"| {item['feature']} | {item['status']} |" for item in feature_matrix())
    return "\n".join(rows)


def compile_render_plan(edl: dict[str, Any], *, output: str) -> dict[str, Any]:
    """Compile supported EDL 1.0/1.1 operations; reject all unknown operations."""
    if not isinstance(edl, dict) or edl.get("schema_version") not in {"1.0", "1.1"}:
        raise PlanError("Only EDL schema_version 1.0 or 1.1 is supported")
    version = edl["schema_version"]
    supported_edl_keys = {"schema_version", "project", "frame_rate", "timeline_duration_seconds",
                          "sources", "clips", "decisions", "assumptions", "unresolved_questions",
                          "provenance", "transitions", "title_clips", "render_options"}
    unknown = set(edl) - supported_edl_keys
    if unknown:
        raise PlanError(f"EDL contains unsupported top-level render features: {', '.join(sorted(unknown))}")
    sources = edl.get("sources")
    clips = edl.get("clips")
    if not isinstance(sources, list) or not isinstance(clips, list) or not clips:
        raise PlanError("EDL requires sources and at least one clip")
    source_map = {}
    for source in sources:
        if not isinstance(source, dict) or not isinstance(source.get("id"), str):
            raise PlanError("Every source requires a unique id")
        if source["id"] in source_map:
            raise PlanError(f"Duplicate source id: {source['id']}")
        source_map[source["id"]] = {**source, "resolved_uri": _safe_file(source.get("uri"), "source.uri")}
    if version == "1.0":
        for clip in clips:
            if isinstance(clip, dict) and set(clip) & {"speed", "transform", "audio", "regions", "text"}:
                raise PlanError("EDL 1.0 cannot contain EDL 1.1 clip operations")
        if edl.get("transitions") or edl.get("title_clips"):
            raise PlanError("EDL 1.0 cannot contain transitions or title clips")
    transitions = edl.get("transitions", []) if version == "1.1" else []
    if not isinstance(transitions, list):
        raise PlanError("transitions must be an array")
    transition_map = {}
    for transition in transitions:
        if not isinstance(transition, dict):
            raise PlanError("transition entries must be objects")
        if set(transition) - {"id", "type", "from_clip_id", "to_clip_id", "duration_seconds", "direction"}:
            raise PlanError("transition contains unsupported fields")
        left, right = transition.get("from_clip_id"), transition.get("to_clip_id")
        kind = transition.get("type")
        duration = _number(transition.get("duration_seconds"), "transition.duration_seconds")
        if left == right or not isinstance(left, str) or not isinstance(right, str):
            raise PlanError("transition must connect two distinct clips")
        if kind not in _TRANSITIONS:
            raise PlanError(f"Unsupported transition type: {kind}")
        if duration < 0:
            raise PlanError("transition duration cannot be negative")
        if kind == "match_cut" and duration != 0:
            raise PlanError("match_cut is a zero-duration hard cut")
        key = (left, right)
        if key in transition_map:
            raise PlanError("Duplicate transition for the same clip pair")
        transition_map[key] = {"type": kind, "filter": _TRANSITIONS[kind], "duration_seconds": duration}

    fps = _number(edl.get("frame_rate", 25), "frame_rate")
    if fps <= 0:
        raise PlanError("frame_rate must be positive")
    ordered = sorted(clips, key=lambda c: _number(c.get("timeline_start_seconds"), "timeline_start_seconds")
                     if isinstance(c, dict) else 0)
    planned = []
    clip_ids = set()
    source_paths = []
    for index, clip in enumerate(ordered):
        if not isinstance(clip, dict):
            raise PlanError(f"Clip {index} must be an object")
        unsupported = set(clip) - _CLIP_KEYS
        if unsupported:
            raise PlanError(f"Clip {clip.get('id', index)} contains unsupported render features: {', '.join(sorted(unsupported))}")
        clip_id = clip.get("id")
        if not isinstance(clip_id, str) or not clip_id.strip() or clip_id in clip_ids:
            raise PlanError("Clip ids must be unique non-empty strings")
        clip_ids.add(clip_id)
        if clip.get("media_kind", "video") != "video" or clip.get("track", "V1") != "V1":
            raise PlanError("Renderer A2 supports video clips on V1; separate audio/still/graphic tracks are rejected")
        source_id = clip.get("source_id")
        source = source_map.get(source_id)
        if source is None:
            raise PlanError(f"Clip {clip_id} references an unknown source")
        src_in = _number(clip.get("source_in_seconds"), "source_in_seconds")
        src_out = _number(clip.get("source_out_seconds"), "source_out_seconds")
        start = _number(clip.get("timeline_start_seconds"), "timeline_start_seconds")
        if src_in < 0 or src_out <= src_in or start < 0:
            raise PlanError(f"Clip {clip_id} has invalid timing")
        declared = source.get("duration_seconds")
        if declared is not None and src_out > _number(declared, "source duration") + 1e-6:
            raise PlanError(f"Clip {clip_id} exceeds declared source duration")
        segments = _speed_segments(clip, fps) if version == "1.1" else [{"source_start": src_in, "source_end": src_out,
                      "speed": 1.0, "duration_seconds": src_out - src_in}]
        duration = sum(item["duration_seconds"] for item in segments)
        transform = _validate_transform(clip.get("transform")) if version == "1.1" else None
        if transform and any(frame["time_seconds"] > duration for frame in transform.get("keyframes", [])):
            raise PlanError(f"Clip {clip_id} has transform keyframes beyond its rendered duration")
        audio = clip.get("audio") if version == "1.1" else None
        if audio is not None:
            if not isinstance(audio, dict) or set(audio) - _AUDIO_KEYS:
                raise PlanError(f"Clip {clip_id} audio settings contain unsupported fields")
            gain = _number(audio.get("gain_db", 0), "audio.gain_db")
            if not -96 <= gain <= 24:
                raise PlanError("audio.gain_db must be between -96 and 24")
            fade_in = _number(audio.get("fade_in_seconds", 0), "audio.fade_in_seconds")
            fade_out = _number(audio.get("fade_out_seconds", 0), "audio.fade_out_seconds")
            if fade_in < 0 or fade_out < 0 or fade_in + fade_out > duration + 1e-9:
                raise PlanError("audio fades must fit within the rendered clip duration")
        else:
            audio = {}
        replacement_id = audio.get("replace_source_id")
        if replacement_id is None and "replace_source_in_seconds" in audio:
            raise PlanError("replace_source_in_seconds requires replace_source_id")
        replacement = None
        if replacement_id is not None:
            replacement_source = source_map.get(replacement_id)
            if replacement_source is None or replacement_source.get("media_type") != "audio":
                raise PlanError("audio.replace_source_id must reference a declared audio source")
            replacement = replacement_source["resolved_uri"]
            audio_offset = _number(audio.get("replace_source_in_seconds", 0), "audio.replace_source_in_seconds")
            audio["replace_source_in_seconds"] = audio_offset
        regions = []
        for region in clip.get("regions", []) if version == "1.1" else []:
            if not isinstance(region, dict) or set(region) - _REGION_KEYS:
                raise PlanError("region contains unsupported fields")
            if region.get("operation") not in {"delogo", "inpaint"}:
                raise PlanError("region operation must be delogo or inpaint")
            rect = _validate_rect(region, "region")
            rs = _number(region.get("start_seconds", 0), "region.start_seconds")
            re = _number(region.get("end_seconds", duration), "region.end_seconds")
            if rs < 0 or re <= rs or re > duration + 1e-6:
                raise PlanError("region time range must fit within clip duration")
            regions.append({**rect, "operation": region["operation"], "start_seconds": rs, "end_seconds": re})
        text_spec = _validate_text(clip["text"], f"clip {clip_id}.text") if version == "1.1" and "text" in clip else None
        planned.append({
            "clip_id": clip_id, "source_id": source_id, "source": source["resolved_uri"],
            "source_in_seconds": src_in, "source_out_seconds": src_out,
            "timeline_start_seconds": start, "duration_seconds": duration,
            "speed_segments": segments, "transform": transform, "audio": audio,
            "replacement_audio": replacement, "regions": regions, "text": text_spec,
        })
        source_paths.append(source["resolved_uri"])
        if replacement:
            source_paths.append(replacement)

    for key, transition in transition_map.items():
        if key[0] not in clip_ids or key[1] not in clip_ids:
            raise PlanError(f"Transition references unknown clip: {key}")
        left = next((c for c in planned if c["clip_id"] == key[0]), None)
        right = next((c for c in planned if c["clip_id"] == key[1]), None)
        if left is None or right is None or planned.index(right) != planned.index(left) + 1:
            raise PlanError("Transitions must connect adjacent clips in timeline order")
        if transition["duration_seconds"] > min(left["duration_seconds"], right["duration_seconds"]):
            raise PlanError("Transition duration cannot exceed either adjacent clip")
    for i in range(1, len(planned)):
        left, right = planned[i - 1], planned[i]
        transition = transition_map.get((left["clip_id"], right["clip_id"]))
        overlap = transition["duration_seconds"] if transition else 0.0
        expected_start = left["timeline_start_seconds"] + left["duration_seconds"] - overlap
        if abs(right["timeline_start_seconds"] - expected_start) > 1.0 / fps:
            raise PlanError(f"Clip {right['clip_id']} timeline start does not match preceding clip/transition boundary")

    titles = []
    if version == "1.1":
        for title in edl.get("title_clips", []):
            if not isinstance(title, dict) or set(title) - _TITLE_KEYS:
                raise PlanError("title clip contains unsupported fields")
            start = _number(title.get("timeline_start_seconds"), "title.timeline_start_seconds")
            duration = _number(title.get("duration_seconds"), "title.duration_seconds")
            if start < 0 or duration <= 0 or not isinstance(title.get("id"), str):
                raise PlanError("title clip timing/id is invalid")
            style = title.get("style", {})
            if not isinstance(style, dict):
                raise PlanError("title style must be an object")
            text = _validate_text({"content": title.get("text"), **style}, "title")
            titles.append({"id": title["id"], "start_seconds": start,
                           "duration_seconds": duration, **text})
    final_duration = max(c["timeline_start_seconds"] + c["duration_seconds"] for c in planned)
    if any(title["start_seconds"] + title["duration_seconds"] > final_duration + 1e-6 for title in titles):
        raise PlanError("Title clips cannot extend beyond the rendered picture timeline")
    declared_timeline = edl.get("timeline_duration_seconds")
    if declared_timeline is not None and abs(_number(declared_timeline, "timeline_duration_seconds") - final_duration) > 1.0 / fps:
        raise PlanError("timeline_duration_seconds does not match the rendered timeline")
    options = edl.get("render_options", {})
    if not isinstance(options, dict) or set(options) - {"video_crf", "video_preset", "audio_bitrate", "max_output_size_bytes"}:
        raise PlanError("render_options contains unsupported fields")
    crf_value = _number(options.get("video_crf", 16), "render_options.video_crf")
    max_size_value = _number(options.get("max_output_size_bytes", 29_000_000), "max_output_size_bytes")
    if not crf_value.is_integer() or not 0 <= crf_value <= 23:
        raise PlanError("video_crf must be an integer in range 0..23 (lower is higher quality)")
    if not max_size_value.is_integer() or max_size_value < 1024:
        raise PlanError("max_output_size_bytes must be an integer of at least 1024")
    crf, max_size = int(crf_value), int(max_size_value)
    preset = options.get("video_preset", "slow")
    if preset not in {"ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow", "placebo"}:
        raise PlanError("video_preset is not a supported libx264 preset")
    bitrate = options.get("audio_bitrate", "320k")
    if not isinstance(bitrate, str) or not bitrate.endswith("k") or not bitrate[:-1].isdigit():
        raise PlanError("audio_bitrate must be an integer kilobit rate such as 192k or 320k")
    return {
        "plan_version": "2.0", "output": str(Path(output).expanduser().resolve()),
        "frame_rate": fps, "duration_seconds": final_duration, "clips": planned,
        "transitions": transition_map, "title_clips": titles,
        "source_paths": list(dict.fromkeys(source_paths)),
        "video_crf": crf, "video_preset": preset,
        "audio_bitrate": bitrate,
        "max_output_size_bytes": max_size,
        "operation": "stream_copy" if len(planned) == 1 and planned[0]["source_in_seconds"] == 0
                     and planned[0]["speed_segments"][0]["speed"] == 1
                     and not planned[0]["transform"] and not planned[0]["regions"]
                     and not planned[0]["text"] and not planned[0]["audio"]
                     and not titles and planned[0]["source_out_seconds"] == source_map[planned[0]["source_id"]].get("duration_seconds") else "transcode",
        "limitations": ["Separate audio tracks, stills and graphic compositing remain rejected."],
    }


def write_plan(plan: dict[str, Any], path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(plan, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    return target
