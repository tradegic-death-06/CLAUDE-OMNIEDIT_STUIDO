#!/usr/bin/env python3
"""Turn diagnostic codes into bounded editorial review options, never auto-edits."""
from typing import Any, Dict, List
GUIDANCE={
"VERY_SHORT_SHOT_REVIEW":("Check information legibility and visual orientation.",
 ["Hold the shot longer if the audience needs time to read its information.","Keep it short if its purpose is a deliberate accent, flash, or rapid montage beat."],
 "Do not extend it merely to meet a duration target."),
"LONG_SHOT_REVIEW":("Check whether the shot continues to develop.",
 ["Retain the full duration if performance, movement, tension, or observation develops.","Consider an earlier out-point if the shot has completed its function and loses energy."],
 "Do not shorten a meaningful pause solely because its duration is high."),
"HIGHLY_REGULAR_CUT_PATTERN":("Check whether repeated timing is expressive or mechanical.",
 ["Introduce duration variation where the material supports it.","Preserve regularity when it establishes a deliberate pulse or formal pattern."],
 "Variation is not inherently better than regularity."),
"GLOBAL_RHYTHM_TREND":("Check the sequence-level build or release.",
 ["Support acceleration with increasing urgency, density, or action.","Use longer intervals to create space when the sequence needs a release."],
 "A statistical trend alone does not prove that tension rises or falls."),
"SECTION_TEMPO_SHIFT":("Review the transition between sections.",
 ["Motivate the change with a story, performance, visual, or sound transition.","Add an intermediate rhythmic phase if the change feels abrupt."],
 "A sharp contrast may be intentional and effective."),
"PERFORMANCE_MARKER_NEAR_CUT":("Review the cut against the annotated performance moment.",
 ["Compare an earlier cut, the marked moment, and a later cut.","Listen to the full line and reaction before changing picture timing."],
 "The marker is an editorial cue, not an automatic cut instruction."),
"CUTS_OUTSIDE_BEAT_TOLERANCE":("Review beat-grid alignment in musical context.",
 ["Try the cut on the beat, ahead of it, and behind it, then compare the result.","Keep an offbeat cut when syncopation, phrasing, dialogue, or emotion benefits."],
 "Do not force every cut onto a beat."),
"TIMELINE_GAP":("Check whether the gap is intentional.",
 ["Close it if it is an unintended blank interval.","Preserve it if it represents a deliberate pause or an empty timeline region."],
 "Confirm track layout before treating a gap as an error."),
"SHOT_OVERLAP":("Check whether the overlap represents intentional compositing.",
 ["Inspect track context in the NLE before changing timing.","Correct metadata if the overlap is only an input-order mistake."],
 "The metadata model does not represent all track relationships.")}

def build_recommendations(findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    output=[]
    for finding in findings:
        code=finding.get("code")
        if code not in GUIDANCE: continue
        objective,options,caution=GUIDANCE[code]
        output.append({"finding_code":code,"objective":objective,"review_options":list(options),
            "caution":caution,"evidence":{k:v for k,v in finding.items() if k not in {"message","severity"}},
            "requires_human_review":True})
    return output
