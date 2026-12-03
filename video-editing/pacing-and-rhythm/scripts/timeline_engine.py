#!/usr/bin/env python3
"""Parse and validate editorial timeline metadata without opening media."""
from __future__ import annotations
from typing import Any, Dict, List
import math
from .common_adapter import adapt_timeline

def _number(value: Any, label: str, *, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite")
    if minimum is not None and result < minimum:
        raise ValueError(f"{label} must be >= {minimum}")
    return result

def normalize_timeline(project: Dict[str, Any]) -> Dict[str, Any]:
    project = adapt_timeline(project)
    """Normalize shot boundaries and report gaps/overlaps in sequence-relative seconds."""
    if not isinstance(project, dict):
        raise ValueError("Project input must be a JSON object")
    raw_shots = project.get("shots")
    if not isinstance(raw_shots, list) or not raw_shots:
        raise ValueError("'shots' must be a non-empty array")
    shots, findings, seen = [], [], set()
    for index, raw in enumerate(raw_shots):
        if not isinstance(raw, dict):
            raise ValueError(f"shots[{index}] must be an object")
        shot_id = str(raw.get("id") or "").strip()
        if not shot_id:
            raise ValueError(f"shots[{index}] is missing an id")
        if shot_id in seen:
            raise ValueError(f"Duplicate shot id: {shot_id}")
        seen.add(shot_id)
        start = _number(raw.get("start_seconds"), f"{shot_id}.start_seconds", minimum=0)
        end = _number(raw.get("end_seconds"), f"{shot_id}.end_seconds", minimum=0)
        if end <= start:
            raise ValueError(f"{shot_id}: end_seconds must be greater than start_seconds")
        shot = dict(raw)
        shot.update({"id": shot_id, "start_seconds": start, "end_seconds": end,
                     "duration_seconds": round(end-start, 6)})
        shots.append(shot)
    shots.sort(key=lambda x: (x["start_seconds"], x["end_seconds"], x["id"]))
    cuts = []
    for previous, current in zip(shots, shots[1:]):
        delta = current["start_seconds"] - previous["end_seconds"]
        if delta > 1e-6:
            findings.append({"code":"TIMELINE_GAP","severity":"warning",
                "shot_ids":[previous["id"],current["id"]],"gap_seconds":round(delta,6),
                "message":"A gap exists between consecutive supplied shots."})
        elif delta < -1e-6:
            findings.append({"code":"SHOT_OVERLAP","severity":"warning",
                "shot_ids":[previous["id"],current["id"]],"overlap_seconds":round(abs(delta),6),
                "message":"Supplied shots overlap; confirm whether this is intentional layering or an input error."})
        cuts.append({"from_shot":previous["id"],"to_shot":current["id"],
                     "time_seconds":current["start_seconds"],"gap_or_overlap_seconds":round(delta,6)})
    start_time=min(s["start_seconds"] for s in shots)
    end_time=max(s["end_seconds"] for s in shots)
    duration=end_time-start_time
    if duration <= 0:
        raise ValueError("Timeline duration must be positive")
    return {"title":str(project.get("title") or "Untitled sequence"),
        "frame_rate":project.get("frame_rate"),"start_seconds":start_time,
        "end_seconds":end_time,"duration_seconds":round(duration,6),
        "shot_count":len(shots),"shots":shots,"cuts":cuts,"cut_count":len(cuts),
        "findings":findings,"limitations":[
            "Analysis uses supplied sequence-relative metadata only.",
            "Overlapping shots may represent intentional compositing.",
            "The tool does not inspect video, audio, or native NLE project files."]}

def timeline_summary(normalized: Dict[str, Any]) -> Dict[str, Any]:
    duration=normalized["duration_seconds"]; cuts=normalized["cut_count"]
    return {"shot_count":normalized["shot_count"],"cut_count":cuts,
        "sequence_duration_seconds":duration,
        "cuts_per_minute":round(cuts/duration*60,3) if duration else None,
        "mean_shot_duration_seconds":round(sum(s["duration_seconds"] for s in normalized["shots"])/normalized["shot_count"],3)}
