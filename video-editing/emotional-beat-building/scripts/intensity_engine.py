"""Time-aware descriptive calculations for human-assigned beat intensity."""
from __future__ import annotations

def analyze_intensity(beats: list[dict], sequence_duration: float | None = None) -> dict:
    annotated = sum(b["duration_seconds"] for b in beats)
    weighted = sum(b["duration_seconds"] * b["intensity"] for b in beats)
    peak_value = max(b["intensity"] for b in beats)
    peaks = [b["id"] for b in beats if b["intensity"] == peak_value]
    changes = []
    for left, right in zip(beats, beats[1:]):
        delta = round(right["intensity"] - left["intensity"], 3)
        interval = right["start_seconds"] - left["start_seconds"]
        changes.append({
            "from_beat": left["id"], "to_beat": right["id"], "delta": delta,
            "absolute_delta": abs(delta), "direction": "rise" if delta > 0 else "fall" if delta < 0 else "steady",
            "intensity_change_per_second": round(delta / interval, 3) if interval > 0 else None
        })
    duration = float(sequence_duration) if sequence_duration is not None else max(b["end_seconds"] for b in beats)
    return {
        "duration_weighted_mean": round(weighted / annotated, 3) if annotated else 0.0,
        "annotated_duration_seconds": round(annotated, 3),
        "sequence_duration_seconds": round(duration, 3),
        "annotation_coverage_ratio": round(annotated / duration, 4) if duration else 0.0,
        "unannotated_duration_seconds": round(max(0.0, duration - annotated), 3),
        "peak_intensity": peak_value, "peak_beats": peaks,
        "minimum_intensity": min(b["intensity"] for b in beats),
        "intensity_range": round(peak_value - min(b["intensity"] for b in beats), 3),
        "changes": changes,
        "interpretation": "The weighted mean covers annotated beat time only; gaps are excluded, not treated as zero emotion. Values are human editorial annotations, not audience measurements."
    }
