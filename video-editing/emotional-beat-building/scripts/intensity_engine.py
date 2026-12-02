"""Descriptive calculations for human-assigned beat intensity."""
from __future__ import annotations


def analyze_intensity(beats: list[dict]) -> dict:
    total = sum(b["duration_seconds"] for b in beats)
    weighted = sum(b["duration_seconds"] * b["intensity"] for b in beats)
    peak_value = max(b["intensity"] for b in beats)
    peaks = [b["id"] for b in beats if b["intensity"] == peak_value]
    changes = []
    for left, right in zip(beats, beats[1:]):
        delta = round(right["intensity"] - left["intensity"], 3)
        changes.append({
            "from_beat": left["id"], "to_beat": right["id"],
            "delta": delta, "absolute_delta": abs(delta),
            "direction": "rise" if delta > 0 else "fall" if delta < 0 else "steady"
        })
    return {
        "duration_weighted_mean": round(weighted / total, 3) if total else 0.0,
        "peak_intensity": peak_value,
        "peak_beats": peaks,
        "minimum_intensity": min(b["intensity"] for b in beats),
        "changes": changes,
        "interpretation": "Intensity values are human-supplied editorial annotations, not measurements of audience response."
    }
