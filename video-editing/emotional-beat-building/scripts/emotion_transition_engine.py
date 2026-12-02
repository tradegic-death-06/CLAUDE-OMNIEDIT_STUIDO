"""Comparison of adjacent, explicitly labelled emotional beats."""
from __future__ import annotations


def compare_beats(left: dict, right: dict, profiles: dict | None = None) -> dict:
    a, b = set(left["emotions"]), set(right["emotions"])
    shared = sorted(a & b)
    removed = sorted(a - b)
    added = sorted(b - a)
    delta = round(right["intensity"] - left["intensity"], 3)
    if not added and not removed:
        kind = "continuation"
    elif shared:
        kind = "mixed_state_shift"
    elif delta >= 3:
        kind = "sharp_escalation"
    elif delta <= -3:
        kind = "sharp_release"
    else:
        kind = "emotional_reversal_or_contrast"
    result = {
        "from_beat": left["id"], "to_beat": right["id"],
        "shared_emotions": shared, "emotions_leaving": removed,
        "emotions_entering": added, "intensity_delta": delta,
        "transition_type": kind,
        "gap_seconds": round(max(0.0, right["start_seconds"] - left["end_seconds"]), 3),
        "transition_rationale": right.get("transition_rationale", "")
    }
    if profiles:
        def centroid(labels):
            values = [profiles[x] for x in labels if x in profiles]
            if not values:
                return None
            return {
                "valence": round(sum(v["valence"] for v in values) / len(values), 3),
                "arousal": round(sum(v["arousal"] for v in values) / len(values), 3)
            }
        before, after = centroid(left["emotions"]), centroid(right["emotions"])
        result["profile_shift"] = None if before is None or after is None else {
            "valence_delta": round(after["valence"] - before["valence"], 3),
            "arousal_delta": round(after["arousal"] - before["arousal"], 3)
        }
    return result


def analyze_transitions(beats: list[dict], profiles: dict | None = None) -> list[dict]:
    return [compare_beats(a, b, profiles) for a, b in zip(beats, beats[1:])]
