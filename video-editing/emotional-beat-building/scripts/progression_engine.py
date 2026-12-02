"""Builds a descriptive emotional progression from ordered beats."""
from __future__ import annotations


def analyze_progression(beats: list[dict], transitions: list[dict]) -> dict:
    if not beats:
        return {"sequence_shape": "empty", "stages": [], "emotion_sequence": []}
    peak = max(range(len(beats)), key=lambda i: beats[i]["intensity"])
    first, last = beats[0], beats[-1]
    rising = sum(1 for t in transitions if t["intensity_delta"] > 0)
    falling = sum(1 for t in transitions if t["intensity_delta"] < 0)
    if len(beats) == 1:
        shape = "single_beat"
    elif rising > falling and peak >= len(beats) // 2:
        shape = "predominantly_building"
    elif falling > rising and peak <= len(beats) // 2:
        shape = "predominantly_releasing"
    elif rising and falling:
        shape = "fluctuating"
    else:
        shape = "relatively_level"
    stages = []
    for i, beat in enumerate(beats):
        phase = "opening" if i == 0 else "ending" if i == len(beats) - 1 else "middle"
        if i == peak:
            phase = "annotated_peak"
        elif i < peak and beat["intensity"] < beats[peak]["intensity"]:
            phase = "pre_peak"
        elif i > peak and beat["intensity"] < beats[peak]["intensity"]:
            phase = "post_peak"
        stages.append({
            "beat_id": beat["id"], "phase": phase,
            "emotions": beat["emotions"], "intensity": beat["intensity"],
            "start_seconds": beat["start_seconds"], "end_seconds": beat["end_seconds"]
        })
    return {
        "sequence_shape": shape,
        "annotated_peak_beat": beats[peak]["id"],
        "opening_emotions": first["emotions"],
        "ending_emotions": last["emotions"],
        "stages": stages,
        "emotion_sequence": [b["emotions"] for b in beats],
        "editorial_note": "This is a structural description of annotations, not a judgement that the sequence follows or should follow a prescribed arc."
    }
