#!/usr/bin/env python3
"""Create evidence-linked pacing review findings from analysis outputs."""
from typing import Any, Dict, List

def diagnose(timeline: Dict[str, Any], rhythm: Dict[str, Any], tempo: Dict[str, Any],
             music: Dict[str, Any], performance: Dict[str, Any],
             profile: Dict[str, Any] | None=None) -> List[Dict[str, Any]]:
    profile=profile or {}; findings=list(timeline.get("findings",[]))
    min_shot=float(profile.get("review_shot_below_seconds",0.4))
    max_shot=float(profile.get("review_shot_above_seconds",12.0))
    for shot in timeline["shots"]:
        d=shot["duration_seconds"]
        if d<min_shot:
            findings.append({"code":"VERY_SHORT_SHOT_REVIEW","severity":"info","shot_ids":[shot["id"]],
                "duration_seconds":d,"message":"Review whether the shot has enough screen time for its intended information and effect."})
        if d>max_shot:
            findings.append({"code":"LONG_SHOT_REVIEW","severity":"info","shot_ids":[shot["id"]],
                "duration_seconds":d,"message":"Review the shot's internal development and whether its full duration is purposeful."})
    if rhythm.get("pattern")=="regular" and rhythm.get("interval_count",0)>=4:
        findings.append({"code":"HIGHLY_REGULAR_CUT_PATTERN","severity":"info",
            "message":"Cut intervals are unusually consistent; confirm that the regularity is intentional rather than mechanical."})
    if rhythm.get("trend") in {"shortening_intervals","lengthening_intervals"}:
        findings.append({"code":"GLOBAL_RHYTHM_TREND","severity":"info","trend":rhythm["trend"],
            "message":"The cut intervals show an overall trend. Check whether it supports the sequence's dramatic progression."})
    for transition in tempo.get("transitions",[]):
        if abs(transition["density_change_cuts_per_minute"])>=float(profile.get("section_density_change_review_cpm",8.0)):
            findings.append({"code":"SECTION_TEMPO_SHIFT","severity":"warning","transition":transition,
                "message":"A substantial change in cut density occurs between adjacent sections; review the transition in context."})
    for marker in performance.get("markers",[]):
        if marker["near_cut"]:
            findings.append({"code":"PERFORMANCE_MARKER_NEAR_CUT","severity":"info","marker_id":marker["id"],
                "marker_type":marker["type"],"cut_time_seconds":marker["nearest_cut_seconds"],
                "message":"A supplied performance marker is close to a cut; review whether the edit preserves the intended pause, reaction, gesture, or emphasis."})
    if music.get("available"):
        tolerance=music["alignment_tolerance_ms"]
        offbeat=[c for c in music["cuts"] if c["absolute_offset_ms"]>tolerance]
        if offbeat:
            findings.append({"code":"CUTS_OUTSIDE_BEAT_TOLERANCE","severity":"info","count":len(offbeat),
                "tolerance_ms":tolerance,"message":"Some cuts fall outside the supplied beat-grid tolerance. This may be intentional; review musical phrasing and dramatic timing."})
    return findings
