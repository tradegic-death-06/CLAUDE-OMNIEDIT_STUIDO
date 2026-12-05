"""Compile the supported, deterministic EDL subset into an FFmpeg plan."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .errors import PlanError


def _number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise PlanError(f"{label} must be a finite number")
    return float(value)


def compile_render_plan(edl: dict[str, Any], *, output: str) -> dict[str, Any]:
    """Compile a conservative EDL subset.

    Version 1 executes a single non-overlapping V1 picture sequence. It preserves
    each source's embedded audio. Separate audio tracks, stills, graphics, effects,
    transitions and retiming are rejected rather than silently ignored.
    """
    if not isinstance(edl, dict) or edl.get("schema_version") not in {"1.0", "1.1"}:
        raise PlanError("Only EDL schema_version 1.0 or 1.1 is supported")
    if edl.get("transitions") or edl.get("title_clips"):
        raise PlanError("This renderer cannot execute EDL transitions or title_clips")
    supported_edl_keys = {"schema_version", "project", "frame_rate", "timeline_duration_seconds",
                          "sources", "clips", "decisions", "assumptions", "unresolved_questions",
                          "provenance", "transitions", "title_clips"}
    unknown_edl_keys = set(edl) - supported_edl_keys
    if unknown_edl_keys:
        raise PlanError(f"EDL contains unsupported top-level render features: {', '.join(sorted(unknown_edl_keys))}")
    supported_clip_keys = {"id", "source_id", "source_in_seconds", "source_out_seconds",
                           "timeline_start_seconds", "track", "media_kind", "role",
                           "editorial_intent", "rationale", "evidence_refs"}
    for index, item in enumerate(edl.get("clips", [])):
        if isinstance(item, dict):
            unsupported = set(item) - supported_clip_keys
            if unsupported:
                raise PlanError(f"Clip {item.get('id', index)} contains unsupported render features: {', '.join(sorted(unsupported))}")
    sources = edl.get("sources")
    clips = edl.get("clips")
    if not isinstance(sources, list) or not isinstance(clips, list) or not clips:
        raise PlanError("EDL requires sources and at least one clip")
    source_map = {item.get("id"): item for item in sources if isinstance(item, dict)}
    ordered = sorted(clips, key=lambda item: _number(item.get("timeline_start_seconds"), "timeline_start_seconds"))
    planned = []
    cursor = 0.0
    fps = edl.get("frame_rate")
    fps = _number(fps, "frame_rate") if fps is not None else None
    for index, clip in enumerate(ordered):
        if not isinstance(clip, dict):
            raise PlanError(f"Clip {index} must be an object")
        kind = clip.get("media_kind", "video")
        track = clip.get("track", "V1")
        if kind != "video" or track != "V1":
            raise PlanError("Renderer v1 supports video clips on V1 only; separate audio/still/graphic tracks are not silently dropped")
        start = _number(clip.get("timeline_start_seconds"), "timeline_start_seconds")
        src_in = _number(clip.get("source_in_seconds"), "source_in_seconds")
        src_out = _number(clip.get("source_out_seconds"), "source_out_seconds")
        if src_in < 0 or src_out <= src_in or start < 0:
            raise PlanError(f"Clip {clip.get('id')} has invalid timing")
        if abs(start - cursor) > (0.5 / fps if fps else 1e-6):
            raise PlanError("Renderer v1 requires contiguous V1 clips; timeline gaps/overlaps need explicit gap/transition support")
        source = source_map.get(clip.get("source_id"))
        if source is None or not isinstance(source.get("uri"), str):
            raise PlanError(f"Clip {clip.get('id')} references an unknown source")
        source_path = Path(source["uri"]).expanduser().resolve()
        if not source_path.is_file():
            raise PlanError(f"Source media does not exist: {source_path}")
        duration = source.get("duration_seconds")
        if duration is not None and src_out > _number(duration, "source duration") + 1e-6:
            raise PlanError(f"Clip {clip.get('id')} exceeds declared source duration")
        planned.append({
            "clip_id": clip.get("id"), "source": str(source_path),
            "source_in_seconds": src_in, "source_out_seconds": src_out,
            "duration_seconds": src_out - src_in,
            "start_frame": round(src_in * fps) if fps else None,
            "end_frame": round(src_out * fps) if fps else None,
        })
        cursor += src_out - src_in
    return {
        "plan_version": "1.0", "output": str(Path(output).expanduser().resolve()),
        "frame_rate": fps, "duration_seconds": cursor, "clips": planned,
        "operation": "stream_copy" if len(planned) == 1 and planned[0]["source_in_seconds"] == 0 else "transcode",
        "limitations": ["Renderer supports a contiguous V1 picture sequence only; EDL 1.1 transitions, speed, transforms, audio processing/replacement, inpaint/delogo and titles are explicitly rejected.",
                       "Separate audio tracks, J/L-cuts, stills, graphics, effects, transitions and retiming are rejected.",
                       "Multi-clip edits are re-encoded for frame-accurate trims; a full-source single clip can use stream copy."],
    }


def write_plan(plan: dict[str, Any], path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(plan, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    return target
