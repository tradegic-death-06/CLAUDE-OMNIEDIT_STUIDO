"""Comparison of adjacent, explicitly labelled emotional beats."""
from __future__ import annotations

def _centroid(labels: list[str], profiles: dict) -> dict | None:
    values = [profiles[x] for x in labels if x in profiles]
    if not values:
        return None
    return {axis: round(sum(v[axis] for v in values) / len(values), 3) for axis in ("valence", "arousal")}

def compare_beats(left: dict, right: dict, profiles: dict | None = None) -> dict:
    a, b = set(left["emotions"]), set(right["emotions"])
    shared, removed, added = sorted(a & b), sorted(a - b), sorted(b - a)
    delta = round(right["intensity"] - left["intensity"], 3)
    if added or removed:
        kind = "mixed_state_shift" if shared else (
            "sharp_escalation" if delta >= 3 else "sharp_release" if delta <= -3 else "emotional_reversal_or_contrast"
        )
    else:
        kind = "continuity_with_escalation" if delta >= 3 else (
            "continuity_with_release" if delta <= -3 else "continuation"
        )
    left_start, right_start = left.get("start_seconds"), right.get("start_seconds")
    result = {
        "from_beat": left["id"], "to_beat": right["id"],
        "shared_emotions": shared, "emotions_leaving": removed, "emotions_entering": added,
        "intensity_delta": delta, "transition_type": kind,
        "gap_seconds": round(max(0.0, right_start - left["end_seconds"]), 3),
        "onset_interval_seconds": round(right_start - left_start, 3) if left_start is not None and right_start is not None else None,
        "transition_rationale": right.get("transition_rationale", "")
    }
    if profiles:
        before, after = _centroid(left["emotions"], profiles), _centroid(right["emotions"], profiles)
        result["profile_shift"] = None if before is None or after is None else {
            "before": before, "after": after,
            "valence_delta": round(after["valence"] - before["valence"], 3),
            "arousal_delta": round(after["arousal"] - before["arousal"], 3)
        }
    return result

def analyze_transitions(beats: list[dict], profiles: dict | None = None) -> list[dict]:
    return [compare_beats(a, b, profiles) for a, b in zip(beats, beats[1:])]
