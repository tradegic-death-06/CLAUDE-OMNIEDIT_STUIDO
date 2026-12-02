#!/usr/bin/env python3
"""Turn diagnostic codes into bounded editorial options, never automatic edits."""
from typing import Any, Dict, List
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
