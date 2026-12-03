"""Strict validation and adapters for shared timeline data."""
import math
from .models import Shot, Timeline

def _number(value, label, minimum=None):
    if isinstance(value, bool) or not isinstance(value, (int,float)) or not math.isfinite(value): raise ValueError(f"{label} must be a finite number")
    value=float(value)
    if minimum is not None and value < minimum: raise ValueError(f"{label} must be >= {minimum}")
    return value

def validate_shot(shot: Shot):
    if not isinstance(shot.id,str) or not shot.id.strip(): raise ValueError("Shot id must be a non-empty string")
    start,end=_number(shot.start,f"{shot.id}.start",0),_number(shot.end,f"{shot.id}.end",0)
    if end <= start: raise ValueError(f"{shot.id}.end must be greater than start")
    if shot.frame_rate is not None: _number(shot.frame_rate,f"{shot.id}.frame_rate",0.000001)
    if not isinstance(shot.tags,list) or any(not isinstance(x,str) for x in shot.tags): raise ValueError(f"{shot.id}.tags must be strings")
    if not isinstance(shot.features,dict) or (shot.audio is not None and not isinstance(shot.audio,dict)): raise ValueError(f"{shot.id} features/audio must be objects")

def validate_timeline(timeline: Timeline):
    if not isinstance(timeline,Timeline): raise ValueError("Expected Timeline")
    if not timeline.shots: raise ValueError("Timeline must contain at least one shot")
    if timeline.frame_rate is not None: _number(timeline.frame_rate,"frame_rate",0.000001)
    if not isinstance(timeline.metadata,dict): raise ValueError("Timeline metadata must be an object")
    ids=set(); last=-1.0
    for shot in timeline.shots:
        validate_shot(shot)
        if shot.id in ids: raise ValueError(f"Duplicate shot id: {shot.id}")
        ids.add(shot.id)
        if shot.start < last: raise ValueError("Shots must be ordered by start time")
        last=shot.start
    max_end=max(x.end for x in timeline.shots)
    if timeline.duration is not None and _number(timeline.duration,"duration",0.000001)+1e-9 < max_end: raise ValueError("A shot ends after declared timeline duration")
    transition_ids=set()
    for item in timeline.transitions:
        if not item.id or item.id in transition_ids: raise ValueError("Transition ids must be non-empty and unique")
        transition_ids.add(item.id)
        if item.from_shot not in ids or item.to_shot not in ids: raise ValueError(f"Transition {item.id} references an unknown shot")
        at=_number(item.at,f"{item.id}.at",0)
        if at > (timeline.duration if timeline.duration is not None else max_end)+1e-9: raise ValueError(f"Transition {item.id} is after timeline duration")
        if not isinstance(item.features,dict): raise ValueError(f"Transition {item.id}.features must be an object")
    return timeline

def timeline_from_legacy(value: dict):
    """Accept legacy start_seconds/end_seconds and duration_seconds keys."""
    timeline=Timeline.from_dict(value)
    timeline=Timeline(sorted(timeline.shots,key=lambda x:(x.start,x.end,x.id)),timeline.transitions,timeline.duration,timeline.frame_rate,timeline.title,timeline.metadata)
    return validate_timeline(timeline)
