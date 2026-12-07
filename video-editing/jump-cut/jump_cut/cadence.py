"""Sequence-level checks: rate, repetition and rhythm across all cuts."""
from __future__ import annotations

import statistics
from typing import Any


def _runs(flags: list[bool]) -> list[tuple[int, int]]:
    """Return (start, length) of every run of True values."""
    runs, start = [], None
    for index, flag in enumerate(flags + [False]):
        if flag and start is None:
            start = index
        elif not flag and start is not None:
            runs.append((start, index - start))
            start = None
    return runs


def analyze(segments: list[dict[str, Any]], transitions: list[dict[str, Any]],
            profile: dict[str, Any]) -> dict[str, Any]:
    """Measure cut rate and flag unvaried, mechanical or metronomic editing."""
    c = profile["cadence"]
    durations = [s["duration"] for s in segments]
    span = segments[-1]["end"] - segments[0]["start"]
    findings: list[dict[str, Any]] = []

    cuts_per_minute = round((len(segments) - 1) / (span / 60.0), 2) if span > 0 else None
    if cuts_per_minute is not None and cuts_per_minute > c["max_cuts_per_minute"]:
        findings.append({"code": "cut_rate_high", "severity": "warning",
                         "message": f"{cuts_per_minute} cuts per minute exceeds the profile limit "
                                    f"of {c['max_cuts_per_minute']}."})
    short = [s["id"] for s in segments if s["duration"] < c["min_segment_s"]]
    if short:
        findings.append({"code": "segments_too_short", "severity": "warning",
                         "message": f"{len(short)} segment(s) are shorter than {c['min_segment_s']} s: "
                                    + ", ".join(short[:8]) + ("..." if len(short) > 8 else "")})

    min_change = profile["visual"]["min_scale_change"]
    unvaried = [t["same_setup"] is True and t["measures"]["scale_change"] is not None
                and t["measures"]["scale_change"] < min_change and "cutaway" not in t["covers"]
                for t in transitions]
    for start, length in _runs(unvaried):
        if length > c["max_same_framing_run"]:
            findings.append({
                "code": "unvaried_jump_run", "severity": "warning",
                "message": f"{length} consecutive cuts from {transitions[start]['from_segment']} keep "
                           f"the same framing (scale change under {min_change:.0%}); vary subject "
                           "size or cover some cuts."})

    direction = []
    for t in transitions:
        sc, later = t["measures"]["scale_change"], t["scale_direction"]
        direction.append(later if sc is not None and sc >= min_change else 0)
    flip = [direction[i] != 0 and direction[i + 1] != 0 and direction[i] != direction[i + 1]
            for i in range(len(direction) - 1)]
    for start, length in _runs(flip):
        if length + 1 >= c["max_alternation_run"]:
            findings.append({
                "code": "mechanical_alternation", "severity": "warning",
                "message": f"Subject size alternates in/out for {length + 1} consecutive cuts from "
                           f"{transitions[start]['from_segment']}; a fixed in-out pattern becomes "
                           "visible. Vary the step size or hold one framing for a beat."})

    cv = None
    if len(durations) >= 5:
        mean = statistics.fmean(durations)
        cv = round(statistics.pstdev(durations) / mean, 3) if mean > 0 else None
        if cv is not None and cv < c["metronome_cv"]:
            findings.append({
                "code": "metronomic_rhythm", "severity": "warning",
                "message": f"Segment lengths vary by only {cv:.0%} (limit {c['metronome_cv']:.0%}); "
                           "cuts land on a fixed beat. Let thought length decide some cut points."})

    return {"segment_count": len(segments), "span_s": round(span, 3),
            "cuts_per_minute": cuts_per_minute,
            "mean_segment_s": round(statistics.fmean(durations), 3),
            "shortest_segment_s": round(min(durations), 3),
            "longest_segment_s": round(max(durations), 3),
            "duration_variation": cv, "findings": findings}
