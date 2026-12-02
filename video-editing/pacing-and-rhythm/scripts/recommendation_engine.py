#!/usr/bin/env python3
"""Turn diagnostic codes into bounded editorial options, never automatic edits."""
from typing import Any, Dict, List
import math
GUIDANCE={
"VERY_SHORT_SHOT_REVIEW":("Check information legibility and visual orientation.",["Hold longer if the audience needs time to read the image.","Keep it short if it is a deliberate accent or montage beat."],"Do not extend it merely to meet a duration target."),
"LONG_SHOT_REVIEW":("Check whether the shot continues to develop.",["Retain the duration if performance, movement, tension or observation develops.","Consider an earlier out-point if the shot has completed its function."],"Do not shorten a meaningful pause solely because it is long."),
"HIGHLY_REGULAR_CUT_PATTERN":("Check whether repeated timing is expressive or mechanical.",["Introduce variation where the material supports it.","Preserve regularity when it establishes a deliberate pulse."],"Variation is not inherently better."),
"POSSIBLE_ALTERNATING_RHYTHM":("Inspect the apparent short-long alternation.",["Compare the pattern against action, dialogue turns and musical phrasing.","Preserve it if it creates a useful call-and-response or visual pulse."],"A statistical alternation may be incidental."),
"CLUSTERED_CUT_ACTIVITY":("Review the concentrated run of short intervals.",["Check whether the cluster clarifies action or compresses information.","Consider a longer release shot before or after the cluster."],"High cut density does not automatically mean high energy."),
"GLOBAL_RHYTHM_TREND":("Check sequence-level acceleration or deceleration.",["Support tightening with meaningful escalation when appropriate.","Use longer intervals to create space when the sequence needs release."],"A statistical trend does not prove rising or falling tension."),
"SECTION_TEMPO_SHIFT":("Review the transition between sections.",["Motivate the change with story, performance, visual or sound transition.","Use an intermediate rhythmic phase if the change feels abrupt."],"A sharp contrast may be intentional."),
"PERFORMANCE_MARKER_NEAR_CUT":("Review the cut against the annotated performance moment.",["Compare earlier and later out-points around the marked event.","Listen to the complete line and reaction before changing picture timing."],"The marker is a cue, not an automatic cut instruction."),
"CUT_DURING_PERFORMANCE_EVENT":("Inspect cuts that occur during an annotated performance event.",["Compare preserving the complete event with cutting within it.","Check speaker/listener continuity and whether the event's meaning changes."],"A cut during an event can be deliberate; annotation boundaries may be approximate."),
"CUTS_OUTSIDE_BEAT_TOLERANCE":("Review beat-grid alignment in musical context.",["Compare on-grid, ahead-of-grid and behind-grid alternatives.","Keep off-grid timing when syncopation, phrasing or performance benefits."],"Do not force every cut onto a beat."),
"CUT_NEAR_MUSICAL_PHRASE_BOUNDARY":("Evaluate the cut against the larger musical phrase.",["Compare the phrase boundary with the visual action or narrative turn.","Try a cut at the phrase boundary and one at the meaningful performance moment."],"Phrase alignment is a reference, not a rule."),
"MUSICAL_TEMPO_MAP_PRESENT":("Review picture rhythm around supplied tempo changes.",["Check whether cut density evolves with or deliberately resists the new tempo.","Confirm that tempo-segment anchors match the actual recording."],"The tool does not verify the supplied tempo map."),
"TIMELINE_GAP":("Check whether the gap is intentional.",["Close it if it is an unintended blank interval.","Preserve it if it represents a deliberate pause or empty region."],"Confirm track layout before treating a gap as an error."),
"SHOT_OVERLAP":("Check whether the overlap represents intentional compositing.",["Inspect track context in the NLE before changing timing.","Correct metadata if the overlap is only an input-order mistake."],"The flattened metadata model does not represent all track relationships.")
}
def build_recommendations(findings: List[Dict[str,Any]]) -> List[Dict[str,Any]]:
    output=[]
    for finding in findings:
        item=GUIDANCE.get(finding.get("code"))
        if not item: continue
        objective,options,caution=item
        output.append({"finding_code":finding["code"],"objective":objective,"review_options":list(options),
            "caution":caution,"evidence":{k:v for k,v in finding.items() if k not in {"message","severity"}},
            "requires_human_review":True})
    return output

def compare_cut_alternatives(timeline: Dict[str,Any], alternatives: List[Dict[str,Any]],
                             music: Dict[str,Any] | None=None,
                             performance: Dict[str,Any] | None=None) -> List[Dict[str,Any]]:
    """Compare explicitly proposed cut times using measurable context, without ranking taste."""
    if not isinstance(alternatives,list): raise ValueError("cut_alternatives must be an array")
    start=float(timeline["start_seconds"]); end=float(timeline["end_seconds"])
    cut_times=[float(c["time_seconds"]) for c in timeline.get("cuts",[])]
    shot_bounds=[(float(s["start_seconds"]),float(s["end_seconds"]),s["id"]) for s in timeline["shots"]]
    performance_markers=(performance or {}).get("markers",[])
    music_cuts=(music or {}).get("cuts",[])
    output=[]; seen=set()
    for index,item in enumerate(alternatives):
        if not isinstance(item,dict): raise ValueError(f"cut_alternatives[{index}] must be an object")
        aid=str(item.get("id") or f"alternative-{index+1}")
        if aid in seen: raise ValueError(f"Duplicate cut alternative id: {aid}")
        seen.add(aid)
        t=item.get("cut_time_seconds")
        if isinstance(t,bool) or not isinstance(t,(int,float)) or not math.isfinite(float(t)):
            raise ValueError(f"{aid}.cut_time_seconds must be finite")
        t=float(t)
        if not start<=t<=end: raise ValueError(f"{aid}.cut_time_seconds must fall within the sequence")
        left=[s for s in shot_bounds if s[0]<t]
        right=[s for s in shot_bounds if s[1]>t]
        containing=[s for s in shot_bounds if s[0]<t<s[1]]
        prev_cut=max((x for x in cut_times if x<t),default=None)
        next_cut=min((x for x in cut_times if x>t),default=None)
        nearest_marker=min(performance_markers,key=lambda m:abs(float(m["time_seconds"])-t)) if performance_markers else None
        nearest_music=min(music_cuts,key=lambda m:abs(float(m["cut_time_seconds"])-t)) if music_cuts else None
        output.append({"id":aid,"cut_time_seconds":round(t,6),"rationale":item.get("rationale"),
            "inside_shot_ids":[s[2] for s in containing],
            "distance_to_nearest_performance_marker_seconds":round(abs(t-float(nearest_marker["time_seconds"])),6) if nearest_marker else None,
            "nearest_performance_marker_id":nearest_marker["id"] if nearest_marker else None,
            "distance_to_nearest_existing_cut_seconds":round(min(abs(t-x) for x in cut_times),6) if cut_times else None,
            "previous_existing_cut_seconds":prev_cut,"next_existing_cut_seconds":next_cut,
            "distance_to_supplied_music_grid_ms":round(abs(float(nearest_music["offset_from_grid_ms"])+(t-float(nearest_music["cut_time_seconds"]))*1000),3) if nearest_music else None,
            "review_note":"Compare this candidate in playback. The metrics describe proximity and timeline context; they do not rank editorial quality."})
    return output
