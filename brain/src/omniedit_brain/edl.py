"""Validate and summarize a non-destructive, source-referenced editorial EDL.

This module validates explicit editorial decisions. It does not infer story meaning,
choose cuts, decode media, modify timelines, or render output.
"""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Any


class EDLValidationError(ValueError):
    """Raised when an EDL cannot be parsed or validated."""


def _finite_number(value: Any) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value)
    except (OverflowError, TypeError):
        return False


def _timeline_span(source_in: float, source_out: float, speed: Any) -> float:
    """Seconds a clip occupies on the timeline after its speed change.

    A constant speed divides the source span; a linear speed ramp integrates 1/speed over
    the span exactly as the renderer plans it. Malformed speeds are reported elsewhere, so
    they fall back to the unchanged source span here.
    """
    span = source_out - source_in
    if _finite_number(speed):
        return span / speed if speed > 0 else span
    if not (isinstance(speed, dict) and speed.get("mode") == "ramp" and isinstance(speed.get("keyframes"), list)):
        return span
    points: list[tuple[float, float]] = []
    for key in speed["keyframes"]:
        if not isinstance(key, dict) or not _finite_number(key.get("time_seconds")) \
                or not _finite_number(key.get("speed")) or key["speed"] <= 0 \
                or (points and key["time_seconds"] <= points[-1][0]) or key["time_seconds"] < 0 \
                or key["time_seconds"] > span:
            return span
        points.append((float(key["time_seconds"]), float(key["speed"])))
    if len(points) < 2:
        return span

    def value_at(t: float) -> float:
        if t <= points[0][0]:
            return points[0][1]
        if t >= points[-1][0]:
            return points[-1][1]
        for (ta, va), (tb, vb) in zip(points, points[1:]):
            if ta <= t <= tb:
                return va + (vb - va) * ((t - ta) / (tb - ta))
        return points[-1][1]

    bounds = [0.0] + [t for t, _ in points if 0 < t < span] + [span]
    total = 0.0
    for left, right in zip(bounds, bounds[1:]):
        pieces = max(1, math.ceil((right - left) / 0.25))
        for i in range(pieces):
            a, b = left + (right - left) * i / pieces, left + (right - left) * (i + 1) / pieces
            va, vb = value_at(a), value_at(b)
            total += (b - a) / va if abs(vb - va) < 1e-9 else (b - a) * math.log(vb / va) / (vb - va)
    return total


def _issue(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "path": path, "message": message}


def validate_edl(document: Any) -> list[dict[str, str]]:
    """Return deterministic validation issues; an empty list means structurally valid."""
    issues: list[dict[str, str]] = []
    if not isinstance(document, dict):
        return [_issue("EDL_NOT_OBJECT", "$", "EDL root must be an object")]

    if document.get("schema_version") not in {"1.0", "1.1"}:
        issues.append(_issue("UNSUPPORTED_SCHEMA_VERSION", "$.schema_version", "schema_version must be '1.0' or '1.1'"))

    project = document.get("project")
    if not isinstance(project, dict) or not isinstance(project.get("title"), str) or not project["title"].strip():
        issues.append(_issue("PROJECT_TITLE_REQUIRED", "$.project.title", "A non-empty project title is required"))

    fps = document.get("frame_rate")
    if fps is not None and (not _finite_number(fps) or fps <= 0):
        issues.append(_issue("INVALID_FRAME_RATE", "$.frame_rate", "frame_rate must be a positive finite number or null"))

    sources = document.get("sources")
    if not isinstance(sources, list) or not sources:
        issues.append(_issue("SOURCES_REQUIRED", "$.sources", "At least one source asset is required"))
        sources = []

    source_by_id: dict[str, dict[str, Any]] = {}
    for index, source in enumerate(sources):
        path = f"$.sources[{index}]"
        if not isinstance(source, dict):
            issues.append(_issue("SOURCE_NOT_OBJECT", path, "Source asset must be an object"))
            continue
        source_id = source.get("id")
        if not isinstance(source_id, str) or not source_id.strip():
            issues.append(_issue("SOURCE_ID_REQUIRED", path + ".id", "Source id must be non-empty text"))
            continue
        if source_id in source_by_id:
            issues.append(_issue("DUPLICATE_SOURCE_ID", path + ".id", f"Duplicate source id: {source_id}"))
        else:
            source_by_id[source_id] = source
        if not isinstance(source.get("uri"), str) or not source["uri"].strip():
            issues.append(_issue("SOURCE_URI_REQUIRED", path + ".uri", "Source uri must be non-empty text"))
        duration = source.get("duration_seconds")
        if duration is not None and (not _finite_number(duration) or duration <= 0):
            issues.append(_issue("INVALID_SOURCE_DURATION", path + ".duration_seconds", "Source duration must be positive and finite"))

    clips = document.get("clips")
    if not isinstance(clips, list) or not clips:
        issues.append(_issue("CLIPS_REQUIRED", "$.clips", "At least one editorial clip is required"))
        clips = []

    seen_clip_ids: set[str] = set()
    clip_by_id: dict[str, dict[str, Any]] = {}
    by_track: dict[str, list[tuple[float, float, str, int]]] = defaultdict(list)
    maximum_end = 0.0
    for index, clip in enumerate(clips):
        path = f"$.clips[{index}]"
        if not isinstance(clip, dict):
            issues.append(_issue("CLIP_NOT_OBJECT", path, "Clip must be an object"))
            continue
        clip_id = clip.get("id")
        if not isinstance(clip_id, str) or not clip_id.strip():
            issues.append(_issue("CLIP_ID_REQUIRED", path + ".id", "Clip id must be non-empty text"))
        elif clip_id in seen_clip_ids:
            issues.append(_issue("DUPLICATE_CLIP_ID", path + ".id", f"Duplicate clip id: {clip_id}"))
        else:
            seen_clip_ids.add(clip_id)

        if isinstance(clip_id, str) and clip_id.strip():
            clip_by_id[clip_id] = clip

        media_kind = clip.get("media_kind", "video")
        if not isinstance(media_kind, str) or media_kind not in {"video", "audio", "still", "graphic", "title"}:
            issues.append(_issue("INVALID_MEDIA_KIND", path + ".media_kind", "media_kind must be video, audio, still, or graphic"))
            media_kind = "video"

        source_id = clip.get("source_id")
        source = source_by_id.get(source_id) if isinstance(source_id, str) else None
        if source is not None and isinstance(source.get("media_type"), str) and source.get("media_type") in {"video", "audio"} and media_kind in {"video", "audio"} and source["media_type"] != media_kind:
            issues.append(_issue("SOURCE_MEDIA_KIND_MISMATCH", path + ".source_id", "Clip media_kind does not match declared source media_type"))
        if source is None:
            issues.append(_issue("UNKNOWN_SOURCE", path + ".source_id", f"Clip references unknown source: {source_id!r}"))

        source_in = clip.get("source_in_seconds")
        source_out = clip.get("source_out_seconds")
        timeline_start = clip.get("timeline_start_seconds")
        for field, value in (("source_in_seconds", source_in), ("source_out_seconds", source_out), ("timeline_start_seconds", timeline_start)):
            if not _finite_number(value):
                issues.append(_issue("INVALID_TIME", path + "." + field, f"{field} must be a finite number"))
        if _finite_number(source_in) and source_in < 0:
            issues.append(_issue("NEGATIVE_SOURCE_IN", path + ".source_in_seconds", "Source in-point cannot be negative"))
        if _finite_number(source_out) and _finite_number(source_in) and source_out <= source_in:
            issues.append(_issue("NON_POSITIVE_SOURCE_RANGE", path, "source_out_seconds must be greater than source_in_seconds"))
        if _finite_number(timeline_start) and timeline_start < 0:
            issues.append(_issue("NEGATIVE_TIMELINE_START", path + ".timeline_start_seconds", "Timeline start cannot be negative"))

        if source is not None and _finite_number(source_out):
            duration = source.get("duration_seconds")
            if _finite_number(duration) and source_out > duration + 1e-9:
                issues.append(_issue("SOURCE_OUT_OF_BOUNDS", path + ".source_out_seconds", "Clip out-point exceeds declared source duration"))

        track = clip.get("track", "A1" if media_kind == "audio" else "V1")
        if not isinstance(track, str) or not track.strip():
            issues.append(_issue("INVALID_TRACK", path + ".track", "track must be non-empty text"))
            track = "V1"
        if _finite_number(timeline_start) and _finite_number(source_in) and _finite_number(source_out) and source_out > source_in:
            end = timeline_start + _timeline_span(source_in, source_out, clip.get("speed") if document.get("schema_version") == "1.1" else None)
            if not math.isfinite(end):
                issues.append(_issue("TIME_OVERFLOW", path, "Calculated clip end must be finite"))
            else:
                maximum_end = max(maximum_end, end)
                by_track[track].append((timeline_start, end, str(clip_id or index), index))

        refs = clip.get("evidence_refs", [])
        if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            issues.append(_issue("INVALID_EVIDENCE_REFS", path + ".evidence_refs", "evidence_refs must be an array of non-empty strings"))
        for field in ("editorial_intent", "rationale"):
            if field in clip and not isinstance(clip[field], str):
                issues.append(_issue("INVALID_EDITORIAL_TEXT", path + "." + field, field + " must be text"))

    for index, clip in enumerate(clips):
        if not isinstance(clip, dict) or "source_context_clip_id" not in clip:
            continue
        context_id = clip.get("source_context_clip_id")
        context_clip = clip_by_id.get(context_id) if isinstance(context_id, str) else None
        if context_clip is None:
            issues.append(_issue("UNKNOWN_SOURCE_CONTEXT_CLIP", f"$.clips[{index}].source_context_clip_id", "source_context_clip_id must reference an existing picture clip"))
        elif not isinstance(context_clip.get("media_kind", "video"), str) or context_clip.get("media_kind", "video") not in {"video", "still"}:
            issues.append(_issue("INVALID_SOURCE_CONTEXT_CLIP", f"$.clips[{index}].source_context_clip_id", "Audio provenance must reference a picture clip"))
        elif clip.get("media_kind", "video") != "audio":
            issues.append(_issue("SOURCE_CONTEXT_REQUIRES_AUDIO", f"$.clips[{index}].source_context_clip_id", "source_context_clip_id is only valid on audio clips"))

    transition_overlaps: dict[tuple[str, str], float] = {}
    if document.get("schema_version") == "1.1" and isinstance(document.get("transitions", []), list):
        for transition in document.get("transitions", []):
            if not isinstance(transition, dict):
                continue
            left, right, duration = (transition.get("from_clip_id"),
                                     transition.get("to_clip_id"),
                                     transition.get("duration_seconds"))
            if (isinstance(left, str) and isinstance(right, str) and left != right
                    and _finite_number(duration) and duration >= 0):
                transition_overlaps[(left, right)] = float(duration)

    for track, intervals in by_track.items():
        intervals.sort()
        furthest = None
        for current in intervals:
            if furthest is not None and current[0] < furthest[1] - 1e-9:
                overlap = furthest[1] - current[0]
                allowed = transition_overlaps.get((furthest[2], current[2]))
                if allowed is None or abs(overlap - allowed) > 1e-6:
                    issues.append(_issue(
                        "SAME_TRACK_OVERLAP",
                        f"$.clips[{current[3]}]",
                        f"Clip {current[2]} overlaps clip {furthest[2]} on track {track} without a matching transition",
                    ))
            if furthest is None or current[1] > furthest[1]:
                furthest = current

    declared_duration = document.get("timeline_duration_seconds")
    if declared_duration is not None:
        if not _finite_number(declared_duration) or declared_duration <= 0:
            issues.append(_issue("INVALID_TIMELINE_DURATION", "$.timeline_duration_seconds", "timeline_duration_seconds must be positive and finite"))
        elif declared_duration + 1e-9 < maximum_end:
            issues.append(_issue("TIMELINE_DURATION_TOO_SHORT", "$.timeline_duration_seconds", "Declared timeline duration ends before the final clip"))

    # EDL 1.1 feature validation. Unknown extension fields remain preserved for
    # forward compatibility; known executable features receive strict structural checks.
    if document.get("schema_version") == "1.1":
        transitions = document.get("transitions", [])
        if not isinstance(transitions, list):
            issues.append(_issue("INVALID_TRANSITIONS", "$.transitions", "transitions must be an array"))
            transitions = []
        transition_ids = set()
        for ti, transition in enumerate(transitions):
            p = f"$.transitions[{ti}]"
            if not isinstance(transition, dict):
                issues.append(_issue("TRANSITION_NOT_OBJECT", p, "Transition must be an object"))
                continue
            tid = transition.get("id")
            if not isinstance(tid, str) or not tid.strip() or tid in transition_ids:
                issues.append(_issue("INVALID_TRANSITION_ID", p + ".id", "Transition id must be non-empty and unique"))
            else:
                transition_ids.add(tid)
            if transition.get("type") not in {"dissolve", "crossfade", "fade", "wipe", "dip_to_black", "dip_to_white", "match_cut"}:
                issues.append(_issue("INVALID_TRANSITION_TYPE", p + ".type", "Unsupported transition type"))
            left, right = transition.get("from_clip_id"), transition.get("to_clip_id")
            if not isinstance(left, str) or not isinstance(right, str) or left not in clip_by_id or right not in clip_by_id or left == right:
                issues.append(_issue("INVALID_TRANSITION_CLIPS", p, "Transition must reference two distinct existing clips"))
            duration = transition.get("duration_seconds")
            if not _finite_number(duration) or duration < 0:
                issues.append(_issue("INVALID_TRANSITION_DURATION", p + ".duration_seconds", "Transition duration must be non-negative and finite"))
            if transition.get("type") == "match_cut" and _finite_number(duration) and duration != 0:
                issues.append(_issue("INVALID_TRANSITION_DURATION", p + ".duration_seconds", "match_cut is a zero-duration hard cut"))

        for index, clip in enumerate(clips):
            if not isinstance(clip, dict):
                continue
            p = f"$.clips[{index}]"
            duration = None
            a, b = clip.get("source_in_seconds"), clip.get("source_out_seconds")
            if _finite_number(a) and _finite_number(b) and b > a:
                duration = b - a
            speed = clip.get("speed")
            if speed is not None:
                if _finite_number(speed):
                    if speed <= 0:
                        issues.append(_issue("INVALID_SPEED", p + ".speed", "Speed must be positive and finite"))
                elif isinstance(speed, dict) and speed.get("mode") == "ramp":
                    keys = speed.get("keyframes")
                    if not isinstance(keys, list) or len(keys) < 2:
                        issues.append(_issue("INVALID_SPEED_RAMP", p + ".speed.keyframes", "Speed ramp requires at least two keyframes"))
                    else:
                        previous = -1.0
                        for ki, key in enumerate(keys):
                            kp = f"{p}.speed.keyframes[{ki}]"
                            if not isinstance(key, dict):
                                issues.append(_issue("INVALID_SPEED_KEYFRAME", kp, "Speed keyframe must be an object"))
                                continue
                            t, v = key.get("time_seconds"), key.get("speed")
                            if not _finite_number(t) or t < 0 or t <= previous or (duration is not None and t > duration):
                                issues.append(_issue("INVALID_SPEED_KEYFRAME_TIME", kp + ".time_seconds", "Keyframe times must be increasing and within clip duration"))
                            if not _finite_number(v) or v <= 0:
                                issues.append(_issue("INVALID_SPEED_KEYFRAME_VALUE", kp + ".speed", "Keyframe speed must be positive and finite"))
                            if _finite_number(t):
                                previous = t
                else:
                    issues.append(_issue("INVALID_SPEED", p + ".speed", "speed must be a positive number or a ramp object"))

            transform = clip.get("transform")
            if transform is not None:
                if not isinstance(transform, dict):
                    issues.append(_issue("INVALID_TRANSFORM", p + ".transform", "transform must be an object"))
                else:
                    crop = transform.get("crop")
                    if crop is not None:
                        if not isinstance(crop, dict):
                            issues.append(_issue("INVALID_CROP", p + ".transform.crop", "crop must be an object"))
                        else:
                            vals = [crop.get(k) for k in ("x", "y", "width", "height")]
                            if not all(_finite_number(v) for v in vals) or vals[0] < 0 or vals[1] < 0 or vals[2] <= 0 or vals[3] <= 0 or vals[0] + vals[2] > 1 or vals[1] + vals[3] > 1:
                                issues.append(_issue("INVALID_CROP", p + ".transform.crop", "Normalized crop rectangle must fit within [0,1]"))
                    zoom = transform.get("zoom")
                    if zoom is not None and (not _finite_number(zoom) or zoom <= 0):
                        issues.append(_issue("INVALID_ZOOM", p + ".transform.zoom", "zoom must be positive and finite"))
                    position = transform.get("position")
                    if position is not None and (not isinstance(position, dict) or not all(_finite_number(position.get(k)) for k in ("x", "y"))):
                        issues.append(_issue("INVALID_POSITION", p + ".transform.position", "position requires finite x and y coordinates"))
                    rotation = transform.get("rotation_degrees")
                    if rotation is not None and not _finite_number(rotation):
                        issues.append(_issue("INVALID_ROTATION", p + ".transform.rotation_degrees", "rotation_degrees must be finite"))
                    keyframes = transform.get("keyframes", [])
                    if not isinstance(keyframes, list):
                        issues.append(_issue("INVALID_TRANSFORM_KEYFRAMES", p + ".transform.keyframes", "keyframes must be an array"))
                    else:
                        previous_time = -1.0
                        for ki, keyframe in enumerate(keyframes):
                            kp = f"{p}.transform.keyframes[{ki}]"
                            if not isinstance(keyframe, dict):
                                issues.append(_issue("INVALID_TRANSFORM_KEYFRAME", kp, "Transform keyframe must be an object"))
                                continue
                            kt = keyframe.get("time_seconds")
                            if not _finite_number(kt) or kt < 0 or kt <= previous_time or (duration is not None and kt > duration):
                                issues.append(_issue("INVALID_TRANSFORM_KEYFRAME_TIME", kp + ".time_seconds", "Keyframe times must increase within clip duration"))
                            if "crop" in keyframe:
                                crop_key = keyframe["crop"]
                                if (not isinstance(crop_key, dict)
                                        or not all(_finite_number(crop_key.get(k)) for k in ("x", "y", "width", "height"))
                                        or crop_key["x"] < 0 or crop_key["y"] < 0
                                        or crop_key["width"] <= 0 or crop_key["height"] <= 0
                                        or crop_key["x"] + crop_key["width"] > 1
                                        or crop_key["y"] + crop_key["height"] > 1):
                                    issues.append(_issue("INVALID_TRANSFORM_KEYFRAME_CROP", kp + ".crop", "Keyframe crop must fit within normalized [0,1] bounds"))
                            if "zoom" in keyframe and (not _finite_number(keyframe["zoom"]) or keyframe["zoom"] <= 0):
                                issues.append(_issue("INVALID_TRANSFORM_KEYFRAME_ZOOM", kp + ".zoom", "Keyframe zoom must be positive and finite"))
                            if "rotation_degrees" in keyframe and not _finite_number(keyframe["rotation_degrees"]):
                                issues.append(_issue("INVALID_TRANSFORM_KEYFRAME_ROTATION", kp + ".rotation_degrees", "Keyframe rotation must be finite"))
                            if "position" in keyframe and (not isinstance(keyframe["position"], dict) or not all(_finite_number(keyframe["position"].get(k)) for k in ("x", "y"))):
                                issues.append(_issue("INVALID_TRANSFORM_KEYFRAME_POSITION", kp + ".position", "Keyframe position requires finite x and y"))
                            if _finite_number(kt):
                                previous_time = kt

            audio = clip.get("audio")
            if audio is not None:
                if not isinstance(audio, dict):
                    issues.append(_issue("INVALID_AUDIO_SETTINGS", p + ".audio", "audio settings must be an object"))
                else:
                    gain = audio.get("gain_db")
                    if gain is not None and (not _finite_number(gain) or gain < -96 or gain > 24):
                        issues.append(_issue("INVALID_AUDIO_GAIN", p + ".audio.gain_db", "gain_db must be between -96 and 24"))
                    fade_in, fade_out = audio.get("fade_in_seconds", 0), audio.get("fade_out_seconds", 0)
                    if not _finite_number(fade_in) or not _finite_number(fade_out) or fade_in < 0 or fade_out < 0 or (duration is not None and fade_in + fade_out > duration):
                        issues.append(_issue("INVALID_AUDIO_FADES", p + ".audio", "Audio fades must be non-negative and fit within the clip"))
                    replacement = audio.get("replace_source_id")
                    if replacement is not None:
                        replacement_source = source_by_id.get(replacement)
                        if replacement_source is None or replacement_source.get("media_type") != "audio":
                            issues.append(_issue("INVALID_AUDIO_REPLACEMENT", p + ".audio.replace_source_id", "Replacement source must reference a declared audio source"))
                        offset = audio.get("replace_source_in_seconds", 0)
                        if not _finite_number(offset) or offset < 0:
                            issues.append(_issue("INVALID_AUDIO_REPLACEMENT_OFFSET", p + ".audio.replace_source_in_seconds", "Replacement audio offset must be non-negative and finite"))

            regions = clip.get("regions", [])
            if not isinstance(regions, list):
                issues.append(_issue("INVALID_REGIONS", p + ".regions", "regions must be an array"))
                regions = []
            for ri, region in enumerate(regions):
                rp = f"{p}.regions[{ri}]"
                if not isinstance(region, dict):
                    issues.append(_issue("INVALID_REGION_OPERATION", rp, "Region must be an object"))
                    continue
                if region.get("operation") not in {"inpaint", "delogo"}:
                    issues.append(_issue("INVALID_REGION_OPERATION", rp, "Region operation must be inpaint or delogo"))
                vals = [region.get(k) for k in ("x", "y", "width", "height")]
                if not all(_finite_number(v) for v in vals) or vals[0] < 0 or vals[1] < 0 or vals[2] <= 0 or vals[3] <= 0 or vals[0] + vals[2] > 1 or vals[1] + vals[3] > 1:
                    issues.append(_issue("INVALID_REGION_BOUNDS", rp, "Normalized region rectangle must fit within [0,1]"))
                rs, re_ = region.get("start_seconds", 0), region.get("end_seconds", duration)
                if not _finite_number(rs) or rs < 0 or (re_ is not None and (not _finite_number(re_) or re_ <= rs or (duration is not None and re_ > duration))):
                    issues.append(_issue("INVALID_REGION_TIME", rp, "Region time range must be positive and within clip duration"))

            text_spec = clip.get("text")
            if clip.get("media_kind") == "title" or text_spec is not None:
                if (not isinstance(text_spec, dict) or not isinstance(text_spec.get("content"), str)
                        or not text_spec["content"].strip() or not isinstance(text_spec.get("font_file"), str)
                        or not text_spec["font_file"].strip()):
                    issues.append(_issue("INVALID_TITLE_TEXT", p + ".text", "Title clips require non-empty text.content and an explicit font_file"))

        title_clips = document.get("title_clips", [])
        if not isinstance(title_clips, list):
            issues.append(_issue("INVALID_TITLE_CLIPS", "$.title_clips", "title_clips must be an array"))
        else:
            title_ids = set()
            for ti, title in enumerate(title_clips):
                tp = f"$.title_clips[{ti}]"
                if not isinstance(title, dict):
                    issues.append(_issue("TITLE_CLIP_NOT_OBJECT", tp, "Title clip must be an object"))
                    continue
                tid, start, dur, txt = title.get("id"), title.get("timeline_start_seconds"), title.get("duration_seconds"), title.get("text")
                if not isinstance(tid, str) or not tid.strip() or tid in title_ids:
                    issues.append(_issue("INVALID_TITLE_ID", tp + ".id", "Title id must be non-empty and unique"))
                else:
                    title_ids.add(tid)
                if not _finite_number(start) or start < 0 or not _finite_number(dur) or dur <= 0:
                    issues.append(_issue("INVALID_TITLE_TIMING", tp, "Title start must be non-negative and duration positive"))
                style = title.get("style", {})
                if not isinstance(txt, str) or not txt.strip() or not isinstance(style, dict) or not isinstance(style.get("font_file"), str) or not style["font_file"].strip():
                    issues.append(_issue("INVALID_TITLE_TEXT", tp + ".text", "Title text and style.font_file must be non-empty"))
                if _finite_number(start) and _finite_number(dur):
                    maximum_end = max(maximum_end, start + dur)

    decisions = document.get("decisions", [])
    if not isinstance(decisions, list):
        issues.append(_issue("INVALID_DECISIONS", "$.decisions", "decisions must be an array"))
    else:
        for index, decision in enumerate(decisions):
            if not isinstance(decision, dict):
                issues.append(_issue("DECISION_NOT_OBJECT", f"$.decisions[{index}]", "Decision record must be an object"))

    return issues


def summarize_edl(document: dict[str, Any]) -> dict[str, Any]:
    """Return a compact structural summary without scoring creative quality."""
    issues = validate_edl(document)
    clips = document.get("clips", []) if isinstance(document, dict) else []
    sources = document.get("sources", []) if isinstance(document, dict) else []
    final_end = 0.0
    track_count = set()
    for clip in clips if isinstance(clips, list) else []:
        if not isinstance(clip, dict):
            continue
        start, source_in, source_out = clip.get("timeline_start_seconds"), clip.get("source_in_seconds"), clip.get("source_out_seconds")
        if all(_finite_number(x) for x in (start, source_in, source_out)) and source_out > source_in:
            final_end = max(final_end, start + source_out - source_in)
        track_value = clip.get("track", "V1")
        track_count.add(track_value if isinstance(track_value, str) else f"<invalid:{type(track_value).__name__}>")
    return {
        "valid": not issues,
        "issue_count": len(issues),
        "source_count": len(sources) if isinstance(sources, list) else 0,
        "clip_count": len(clips) if isinstance(clips, list) else 0,
        "track_count": len(track_count),
        "video_clip_count": sum(1 for item in clips if isinstance(item, dict) and item.get("media_kind", "video") in {"video", "still"}),
        "audio_clip_count": sum(1 for item in clips if isinstance(item, dict) and item.get("media_kind") == "audio"),
        "calculated_duration_seconds": round(final_end, 9),
        "limitations": [
            "Structural validity does not establish that an editorial choice is good, truthful, or contextually appropriate.",
            "EDL 1.0 supports source-referenced video, still, graphic and audio clips on named tracks; transitions, effects, retiming, compositing and rendering are out of scope.",
            "Evidence references are provenance labels; this validator does not independently verify the referenced media or annotations.",
        ],
    }
