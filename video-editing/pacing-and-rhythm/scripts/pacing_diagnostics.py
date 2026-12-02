#!/usr/bin/env python3
"""Create evidence-linked pacing review findings from supplied analysis metadata."""
from typing import Any, Dict, List

def diagnose(timeline: Dict[str,Any], rhythm: Dict[str,Any], tempo: Dict[str,Any],
             music: Dict[str,Any], performance: Dict[str,Any],
             profile: Dict[str,Any] | None=None) -> List[Dict[str,Any]]:
    profile=profile or {}; findings=list(timeline.get("findings",[]))
    short=float(profile.get("review_shot_below_seconds",0.4))
    long=float(profile.get("review_shot_above_seconds",12.0))
    density_limit=float(profile.get("section_density_change_review_cpm",8.0))
    for shot in timeline["shots"]:
        d=shot["duration_seconds"]
        if d<short: findings.append({"code":"VERY_SHORT_SHOT_REVIEW","severity":"info","shot_ids":[shot["id"]],"duration_seconds":d,"message":"Review whether the shot has enough screen time for its intended information and effect."})
        if d>long: findings.append({"code":"LONG_SHOT_REVIEW","severity":"info","shot_ids":[shot["id"]],"duration_seconds":d,"message":"Review the shot's internal development and whether its full duration is purposeful."})
    if rhythm.get("pattern")=="regular" and rhythm.get("interval_count",0)>=4:
        findings.append({"code":"HIGHLY_REGULAR_CUT_PATTERN","severity":"info","message":"Cut intervals are unusually consistent; confirm that the regularity is intentional."})
    if (rhythm.get("alternation") or {}).get("possible_alternation"):
        findings.append({"code":"POSSIBLE_ALTERNATING_RHYTHM","severity":"info","evidence":rhythm["alternation"],"message":"Short and long intervals appear to alternate; inspect whether the pattern is deliberate and expressive."})
    if rhythm.get("cluster_count",0):
        findings.append({"code":"CLUSTERED_CUT_ACTIVITY","severity":"info","evidence":rhythm.get("clusters"),"message":"A cluster of relatively short intervals occurs; review its relationship to action, information and release."})
    if rhythm.get("trend") in {"shortening_intervals","lengthening_intervals"}:
        findings.append({"code":"GLOBAL_RHYTHM_TREND","severity":"info","trend":rhythm["trend"],"message":"Cut intervals show an overall trend. Check whether it supports the dramatic progression."})
    for transition in tempo.get("transitions",[]):
        if abs(transition["density_change_cuts_per_minute"])>=density_limit:
            findings.append({"code":"SECTION_TEMPO_SHIFT","severity":"warning","transition":transition,"message":"A substantial change in cut density occurs between adjacent sections; review the transition in context."})
    for marker in performance.get("markers",[]):
        if marker["near_cut"]:
            findings.append({"code":"PERFORMANCE_MARKER_NEAR_CUT","severity":"info","marker_id":marker["id"],"marker_type":marker["type"],"cut_time_seconds":marker["nearest_cut_seconds"],"message":"A supplied performance marker is close to a cut; review whether the edit preserves the intended moment."})
        if marker.get("cuts_during_event"):
            findings.append({"code":"CUT_DURING_PERFORMANCE_EVENT","severity":"warning","marker_id":marker["id"],"cut_times":marker["cuts_during_event"],"message":"One or more cuts fall within an annotated performance event; review continuity and intended emphasis."})
    if music.get("available"):
        offbeat=[c for c in music["cuts"] if c["absolute_offset_ms"]>music["alignment_tolerance_ms"]]
        if offbeat: findings.append({"code":"CUTS_OUTSIDE_BEAT_TOLERANCE","severity":"info","count":len(offbeat),"tolerance_ms":music["alignment_tolerance_ms"],"message":"Some cuts fall outside the supplied beat-grid tolerance. This may be intentional; review phrasing and dramatic timing."})
        if music.get("tempo_transitions"):
            findings.append({"code":"MUSICAL_TEMPO_MAP_PRESENT","severity":"info","transitions":music["tempo_transitions"],"message":"The supplied music metadata contains tempo changes; check picture transitions against the musical change and its anchor."})
        for cut in music.get("cuts",[]):
            if cut.get("phrase_boundary_distance_ms") is not None and cut["phrase_boundary_distance_ms"]>500:
                continue
        if any(c.get("phrase_boundary_distance_ms") is not None and c["phrase_boundary_distance_ms"]<=150 for c in music.get("cuts",[])):
            findings.append({"code":"CUT_NEAR_MUSICAL_PHRASE_BOUNDARY","severity":"info","message":"At least one cut is near an annotated phrase boundary; assess whether the larger musical phrase supports the edit."})
    return findings
