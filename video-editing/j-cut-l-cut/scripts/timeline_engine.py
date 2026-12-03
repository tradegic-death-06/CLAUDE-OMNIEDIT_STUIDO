"""Validate a simple picture sequence and its separately placed audio clips."""
from __future__ import annotations
import math
from typing import Any
from .common_adapter import adapt_timeline

def _num(value: Any, label: str, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number.")
    value = float(value)
    if minimum is not None and value < minimum:
        raise ValueError(f"{label} must be >= {minimum}.")
    return value

def normalize_project(project: dict) -> dict:
    project = adapt_timeline(project)
    if not isinstance(project, dict):
        raise ValueError("Project root must be an object.")
    title = project.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string.")
    duration = _num(project.get("duration_seconds"), "duration_seconds", 0.000001)
    fps = project.get("frame_rate")
    if fps is not None:
        fps = _num(fps, "frame_rate", 0.000001)
    shots_raw = project.get("shots")
    if not isinstance(shots_raw, list) or len(shots_raw) < 2:
        raise ValueError("shots must contain at least two picture clips.")
    shots, shot_ids = [], set()
    for i, raw in enumerate(shots_raw):
        if not isinstance(raw, dict):
            raise ValueError(f"shots[{i}] must be an object.")
        ident = raw.get("id")
        if not isinstance(ident, str) or not ident.strip() or ident in shot_ids:
            raise ValueError(f"shots[{i}] needs a unique non-empty id.")
        start = _num(raw.get("start_seconds"), f"{ident}.start_seconds", 0)
        end = _num(raw.get("end_seconds"), f"{ident}.end_seconds", 0)
        if end <= start or end > duration + 1e-9:
            raise ValueError(f"{ident} has invalid picture boundaries.")
        scene_id = raw.get("scene_id")
        if scene_id is not None and (not isinstance(scene_id, str) or not scene_id.strip()):
            raise ValueError(f"{ident}.scene_id must be a non-empty string when supplied.")
        shot_ids.add(ident)
        shots.append({**raw, "id": ident, "start_seconds": start, "end_seconds": end})
    if shots != sorted(shots, key=lambda x: (x["start_seconds"], x["end_seconds"])):
        raise ValueError("shots must be supplied in chronological order.")
    for prev, nxt in zip(shots, shots[1:]):
        if nxt["start_seconds"] < prev["end_seconds"] - 1e-9:
            raise ValueError(f"Picture clips {prev['id']} and {nxt['id']} overlap; this analyser expects a single picture lane.")
    audio_raw = project.get("audio_segments", [])
    if not isinstance(audio_raw, list):
        raise ValueError("audio_segments must be a list.")
    scene_ids = {shot.get("scene_id") for shot in shots if shot.get("scene_id") is not None}
    audio, audio_ids = [], set()
    valid_roles = {"dialogue", "production_sound", "ambience", "music", "sound_effect", "voiceover", "other"}
    for i, raw in enumerate(audio_raw):
        if not isinstance(raw, dict):
            raise ValueError(f"audio_segments[{i}] must be an object.")
        ident = raw.get("id")
        if not isinstance(ident, str) or not ident.strip() or ident in audio_ids:
            raise ValueError(f"audio_segments[{i}] needs a unique non-empty id.")
        start = _num(raw.get("start_seconds"), f"{ident}.start_seconds", 0)
        end = _num(raw.get("end_seconds"), f"{ident}.end_seconds", 0)
        if end <= start or end > duration + 1e-9:
            raise ValueError(f"{ident} has invalid audio boundaries.")
        source = raw.get("source_shot_id")
        if source is not None and (not isinstance(source, str) or source not in shot_ids):
            raise ValueError(f"{ident}.source_shot_id must reference a supplied picture clip.")
        source_scene = raw.get("source_scene_id")
        if source_scene is not None and (not isinstance(source_scene, str) or source_scene not in scene_ids):
            raise ValueError(f"{ident}.source_scene_id must reference a supplied scene_id.")
        if source is not None and source_scene is not None:
            raise ValueError(f"{ident} must use source_shot_id or source_scene_id, not both.")
        role = raw.get("role", "other")
        if not isinstance(role, str) or role not in valid_roles:
            raise ValueError(f"{ident}.role must be one of {sorted(valid_roles)}.")
        track = raw.get("track_id", "A1")
        if not isinstance(track, str) or not track.strip():
            raise ValueError(f"{ident}.track_id must be a non-empty string.")
        segment = {**raw, "id": ident, "start_seconds": start, "end_seconds": end,
                   "source_shot_id": source, "source_scene_id": source_scene,
                   "role": role, "track_id": track}
        for field in ("available_preroll_seconds", "available_postroll_seconds"):
            if field in raw:
                segment[field] = _num(raw[field], f"{ident}.{field}", 0)
        for field in ("fade_in_seconds", "fade_out_seconds"):
            if field in raw:
                value = _num(raw[field], f"{ident}.{field}", 0)
                if value > end-start:
                    raise ValueError(f"{ident}.{field} cannot exceed the segment duration.")
                segment[field] = value
        if "speaker_id" in raw and not isinstance(raw["speaker_id"], str):
            raise ValueError(f"{ident}.speaker_id must be a string.")
        if "note" in raw and not isinstance(raw["note"], str):
            raise ValueError(f"{ident}.note must be a string.")
        audio_ids.add(ident)
        audio.append(segment)
    context = project.get("context", "")
    if not isinstance(context, str):
        raise ValueError("context must be a string.")
    return {"title": title.strip(), "duration_seconds": duration, "frame_rate": fps,
            "shots": shots, "audio_segments": audio, "context": context}
