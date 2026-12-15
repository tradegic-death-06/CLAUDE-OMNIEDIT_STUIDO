"""Sequence-level findings: overuse, clustering, repetition and annotation coverage."""
from __future__ import annotations


def sequence_findings(transitions: list[dict], shots: list[dict], profile: dict) -> list[dict]:
    out: list[dict] = []
    strong = [t for t in transitions if t["verdict"] == "strong_candidate"]
    total = shots[-1]["end"] - shots[0]["start"]
    if not strong:
        out.append({"code": "no_strong_candidate", "severity": "info", "message": "No transition reaches the strong-candidate threshold."})
    if total >= 20 and strong:
        per_min = len(strong) / (total / 60)
        if per_min > profile["max_strong_per_minute"]:
            out.append({"code": "smash_cut_overuse", "severity": "warning",
                        "message": f"{len(strong)} strong candidates in {total:.0f}s ({per_min:.1f}/min) exceeds the profile guide of {profile['max_strong_per_minute']:g}/min; repeated shocks lose force."})
    for prev, cur in zip(strong, strong[1:]):
        gap = cur["cut_time"] - prev["cut_time"]
        if gap < profile["min_strong_gap_seconds"]:
            out.append({"code": "strong_cuts_close", "severity": "warning",
                        "message": f"Strong candidates at {prev['cut_time']:.2f}s and {cur['cut_time']:.2f}s are {gap:.1f}s apart (profile guide {profile['min_strong_gap_seconds']:g}s); give the audience time to recover."})
    run = 1
    for prev, cur in zip(strong, strong[1:]):
        consecutive = transitions.index(cur) - transitions.index(prev) == 1
        run = run + 1 if consecutive and prev["dominant_component"] == cur["dominant_component"] else 1
        if run == 3:
            out.append({"code": "same_driver_repeated", "severity": "info",
                        "message": f"Three strong cuts in a row are driven mainly by {cur['dominant_component']}; vary the technique."})
    weak_data = sum(t["verdict"] == "insufficient_annotation" for t in transitions)
    if transitions and weak_data / len(transitions) > 0.5:
        out.append({"code": "low_annotation_coverage", "severity": "warning",
                    "message": f"{weak_data} of {len(transitions)} transitions have too little annotation to score."})
    return out
