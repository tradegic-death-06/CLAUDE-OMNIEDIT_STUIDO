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


def _issue(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "path": path, "message": message}


def validate_edl(document: Any) -> list[dict[str, str]]:
    """Return deterministic validation issues; an empty list means structurally valid."""
    issues: list[dict[str, str]] = []
    if not isinstance(document, dict):
        return [_issue("EDL_NOT_OBJECT", "$", "EDL root must be an object")]

    if document.get("schema_version") != "1.0":
        issues.append(_issue("UNSUPPORTED_SCHEMA_VERSION", "$.schema_version", "schema_version must be '1.0'"))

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
        if not isinstance(media_kind, str) or media_kind not in {"video", "audio", "still", "graphic"}:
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
            end = timeline_start + (source_out - source_in)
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

    for track, intervals in by_track.items():
        intervals.sort()
        furthest = None
        for current in intervals:
            if furthest is not None and current[0] < furthest[1] - 1e-9:
                issues.append(_issue(
                    "SAME_TRACK_OVERLAP",
                    f"$.clips[{current[3]}]",
                    f"Clip {current[2]} overlaps clip {furthest[2]} on track {track}; overlaps are not supported by EDL 1.0",
                ))
            if furthest is None or current[1] > furthest[1]:
                furthest = current

    declared_duration = document.get("timeline_duration_seconds")
    if declared_duration is not None:
        if not _finite_number(declared_duration) or declared_duration <= 0:
            issues.append(_issue("INVALID_TIMELINE_DURATION", "$.timeline_duration_seconds", "timeline_duration_seconds must be positive and finite"))
        elif declared_duration + 1e-9 < maximum_end:
            issues.append(_issue("TIMELINE_DURATION_TOO_SHORT", "$.timeline_duration_seconds", "Declared timeline duration ends before the final clip"))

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
