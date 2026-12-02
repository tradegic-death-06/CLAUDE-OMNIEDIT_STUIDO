"""Relates supplied performance annotations to their declared emotional beat."""
from __future__ import annotations


def analyze_performance(beats: list[dict]) -> list[dict]:
    output = []
    for beat in beats:
        markers = sorted(beat.get("performance", []), key=lambda m: m["time_seconds"])
        output.append({
            "beat_id": beat["id"],
            "marker_count": len(markers),
            "markers": [
                {"time_seconds": m["time_seconds"], "type": m["type"],
                 "duration_seconds": m.get("duration_seconds", 0), "note": m.get("note", "")}
                for m in markers
            ],
            "review_prompt": (
                "Review the annotated performance against the intended emotional beat."
                if markers else
                "Check whether a relevant performance cue should be annotated; absence of metadata does not prove absence of performance."
            )
        })
    return output
