#!/usr/bin/env python3
"""Measure local cut density and compare timeline sections."""
from __future__ import annotations
import statistics, math
from typing import Any, Dict, List

def analyze_tempo(timeline: Dict[str, Any], sections: List[Dict[str, Any]] | None=None,
                  window_seconds: float=15.0) -> Dict[str, Any]:
    if isinstance(window_seconds,bool) or not isinstance(window_seconds,(int,float)) or not math.isfinite(float(window_seconds)) or window_seconds<=0:
        raise ValueError("window_seconds must be a positive finite number")
    start,end=timeline["start_seconds"],timeline["end_seconds"]
    cuts=[float(c["time_seconds"]) for c in timeline["cuts"]]
    if sections is None:
        sections=[]; cursor=start
        while cursor<end-1e-9:
            stop=min(cursor+float(window_seconds),end)
            sections.append({"id":f"window-{len(sections)+1}","start_seconds":cursor,"end_seconds":stop})
            cursor=stop
    results=[]
    for i,section in enumerate(sections):
        if not isinstance(section,dict): raise ValueError(f"sections[{i}] must be an object")
        sid=str(section.get("id") or f"section-{i+1}")
        left,right=section.get("start_seconds"),section.get("end_seconds")
        valid=(not isinstance(left,bool) and isinstance(left,(int,float)) and
               not isinstance(right,bool) and isinstance(right,(int,float)) and
               math.isfinite(float(left)) and math.isfinite(float(right)) and right>left)
        if not valid: raise ValueError(f"{sid}: section requires finite numeric start_seconds < end_seconds")
        local=[t for t in cuts if left<t<=right]; duration=float(right)-float(left)
        results.append({"id":sid,"start_seconds":float(left),"end_seconds":float(right),
            "duration_seconds":round(duration,3),"cut_count":len(local),
            "cuts_per_minute":round(len(local)/duration*60,3),
            "mean_shot_interval_seconds":round(duration/len(local),3) if local else None,
            "declared_goal":section.get("goal"),"desired_pacing":section.get("desired_pacing")})
    densities=[r["cuts_per_minute"] for r in results]; transitions=[]
    for a,b in zip(results,results[1:]):
        delta=b["cuts_per_minute"]-a["cuts_per_minute"]
        transitions.append({"from_section":a["id"],"to_section":b["id"],
            "density_change_cuts_per_minute":round(delta,3),
            "direction":"accelerates" if delta>0.01 else "decelerates" if delta< -0.01 else "similar"})
    return {"sections":results,"transitions":transitions,
        "mean_section_cut_density":round(statistics.mean(densities),3) if densities else None,
        "highest_density_section":max(results,key=lambda x:x["cuts_per_minute"])["id"] if results else None,
        "lowest_density_section":min(results,key=lambda x:x["cuts_per_minute"])["id"] if results else None,
        "limitations":["Cut density is not the same as perceived tempo.",
            "Section boundaries and goals should reflect the editor's actual sequence analysis."]}
