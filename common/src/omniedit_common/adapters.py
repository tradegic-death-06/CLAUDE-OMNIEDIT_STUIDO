"""Compatibility adapters from the shared Timeline contract to skill inputs."""
from __future__ import annotations
from typing import Any
from .validation import timeline_from_legacy

def adapt_shared_timeline(value: dict[str, Any], *, start_field: str = "start_seconds",
                          end_field: str = "end_seconds", duration_field: str = "duration_seconds",
                          time_field: str | None = None, strict: bool = True) -> dict[str, Any]:
    """Map shared Timeline JSON into a skill's field convention.

    Strict mode applies the common contract. Compatibility mode only maps aliases;
    the receiving skill remains responsible for its historical domain validation.
    Neither mode sorts, invents duration, or overwrites an existing time_seconds.
    """
    if not isinstance(value, dict): raise ValueError("Timeline input must be an object")
    shots_raw=value.get("shots")
    if not isinstance(shots_raw,list) or not shots_raw: raise ValueError("Timeline shots must be a non-empty array")
    if "duration" in value and "duration_seconds" in value and value["duration"] != value["duration_seconds"]:
        raise ValueError("Conflicting duration and duration_seconds values")
    if strict:
        timeline=timeline_from_legacy(value)
        title,duration,frame_rate=timeline.title,timeline.duration,timeline.frame_rate
        shots_raw=value["shots"]
        shots=[dict(raw) for raw in shots_raw]
    else:
        title=value.get("title")
        duration=value.get("duration",value.get("duration_seconds"))
        frame_rate=value.get("frame_rate")
        shots=[dict(raw) if isinstance(raw,dict) else raw for raw in shots_raw]
    result=dict(value)
    if title is not None: result["title"]=title
    mapped=[]
    for raw in shots:
        if not isinstance(raw,dict):
            mapped.append(raw); continue
        item=dict(raw)
        start=item.get("start",item.get("start_seconds"))
        end=item.get("end",item.get("end_seconds"))
        if start is not None: item[start_field]=start
        if end is not None: item[end_field]=end
        if time_field and time_field not in item and start is not None: item[time_field]=start
        mapped.append(item)
    result["shots"]=mapped
    if duration is not None: result[duration_field]=duration
    if frame_rate is not None: result["frame_rate"]=frame_rate
    return result
