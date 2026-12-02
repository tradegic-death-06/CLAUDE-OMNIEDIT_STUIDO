#!/usr/bin/env python3
"""Inspect explicitly supplied performance markers around shot boundaries."""
from __future__ import annotations
from typing import Any, Dict, List
import math
ALLOWED_TYPES={"pause","reaction","gesture","line_end","emphasis","breath","other"}

def analyze_performance(timeline: Dict[str, Any], markers: List[Dict[str, Any]] | None=None,
                        boundary_window_seconds: float=0.35) -> Dict[str, Any]:
    if isinstance(boundary_window_seconds,bool) or not isinstance(boundary_window_seconds,(int,float)) or not math.isfinite(float(boundary_window_seconds)) or boundary_window_seconds<0:
        raise ValueError("boundary_window_seconds must be a non-negative finite number")
    if markers is None:
        markers=[]
        for shot in timeline["shots"]:
            for marker in shot.get("performance_markers",[]):
                item=dict(marker); item.setdefault("shot_id",shot["id"]); markers.append(item)
    cuts=[float(c["time_seconds"]) for c in timeline["cuts"]]; normalized=[]
    for index,marker in enumerate(markers):
        if not isinstance(marker,dict): raise ValueError(f"performance marker {index} must be an object")
        t=marker.get("time_seconds")
        if isinstance(t,bool) or not isinstance(t,(int,float)) or not math.isfinite(float(t)) or t<0:
            raise ValueError(f"performance marker {index} requires non-negative finite time_seconds")
        kind=str(marker.get("type") or "other")
        if kind not in ALLOWED_TYPES: raise ValueError(f"Unsupported performance marker type: {kind}")
        nearest=min(cuts,key=lambda c:abs(c-float(t))) if cuts else None
        distance=abs(nearest-float(t)) if nearest is not None else None
        normalized.append({"id":str(marker.get("id") or f"marker-{index+1}"),"type":kind,
            "time_seconds":float(t),"shot_id":marker.get("shot_id"),"note":marker.get("note"),
            "nearest_cut_seconds":nearest,
            "distance_to_nearest_cut_seconds":round(distance,6) if distance is not None else None,
            "near_cut":distance is not None and distance<=boundary_window_seconds})
    return {"marker_count":len(normalized),"markers":normalized,
        "markers_near_cut":[m["id"] for m in normalized if m["near_cut"]],
        "boundary_window_seconds":boundary_window_seconds,
        "limitations":["Markers must be supplied by a human or an external annotation process.",
            "The tool does not infer emotion, intention, truthful performance, blinks, breaths, or dialogue meaning from media.",
            "A marker near a cut is a review prompt, not proof that the cut is wrong."]}
