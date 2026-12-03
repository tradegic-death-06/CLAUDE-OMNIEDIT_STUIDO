"""Descriptive progression analysis without imposing a universal story arc."""
from __future__ import annotations

def analyze_progression(beats: list[dict], transitions: list[dict]) -> dict:
    if not beats:
        return {"sequence_shape": "empty", "stages": [], "emotion_sequence": []}
    values = [b["intensity"] for b in beats]
    peak_value = max(values)
    peak_indices = [i for i, value in enumerate(values) if value == peak_value]
    peak = peak_indices[0]
    rises = sum(t["intensity_delta"] > 0 for t in transitions)
    falls = sum(t["intensity_delta"] < 0 for t in transitions)
    if len(beats) == 1:
        shape = "single_beat"
    elif rises and falls:
        shape = "fluctuating"
    elif rises:
        shape = "predominantly_building"
    elif falls:
        shape = "predominantly_releasing"
    else:
        shape = "relatively_level"
    stages = []
    for i, beat in enumerate(beats):
        if i in peak_indices:
            phase = "peak"
        elif i < peak:
            phase = "pre_peak"
        else:
            phase = "post_peak"
        declared = beat.get("narrative_function")
        stages.append({
            "beat_id": beat["id"], "phase": phase,
            "declared_narrative_function": declared,
            "emotions": beat["emotions"], "intensity": beat["intensity"],
            "start_seconds": beat["start_seconds"], "end_seconds": beat["end_seconds"]
        })
    return {
        "sequence_shape": shape,
        "annotated_peak_beats": [beats[i]["id"] for i in peak_indices],
        "opening_emotions": beats[0]["emotions"], "ending_emotions": beats[-1]["emotions"],
        "stages": stages, "emotion_sequence": [b["emotions"] for b in beats],
        "intensity_direction_counts": {"rises": rises, "falls": falls, "steady": len(transitions) - rises - falls},
        "editorial_note": "Phases describe relative annotated intensity only. The editor's declared narrative function takes precedence; no prescribed emotional arc is assumed."
    }
