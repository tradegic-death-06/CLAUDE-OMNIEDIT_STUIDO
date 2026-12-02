"""Evidence-linked diagnostics for emotional beat structure."""
from __future__ import annotations


def diagnose(project: dict, beats: list[dict], transitions: list[dict], settings: dict) -> list[dict]:
    findings = []
    def add(code, severity, message, evidence):
        findings.append({"code": code, "severity": severity, "message": message, "evidence": evidence})
    gap_min = settings.get("minimum_gap_review_seconds", 0.5)
    spike = settings.get("intensity_spike_delta", 4)
    short_window = settings.get("short_transition_window_seconds", 3)
    for left, right in zip(beats, beats[1:]):
        gap = round(right["start_seconds"] - left["end_seconds"], 3)
        if gap >= gap_min:
            add("EMOTIONAL_GAP", "review", "An interval between annotated beats has no declared emotional beat.", {
                "after_beat": left["id"], "before_beat": right["id"], "gap_seconds": gap
            })
    for transition in transitions:
        if transition["transition_type"] == "emotional_reversal_or_contrast" and not transition["transition_rationale"]:
            add("UNEXPLAINED_EMOTIONAL_REVERSAL", "review", "Adjacent beats change their declared emotion set without a supplied transition rationale.", {
                "from_beat": transition["from_beat"], "to_beat": transition["to_beat"],
                "emotions_leaving": transition["emotions_leaving"], "emotions_entering": transition["emotions_entering"]
            })
        if transition["absolute_intensity_delta"] if "absolute_intensity_delta" in transition else abs(transition["intensity_delta"]) >= spike:
            duration = beats[[b["id"] for b in beats].index(transition["to_beat"])]["start_seconds"] - beats[[b["id"] for b in beats].index(transition["from_beat"])]["start_seconds"]
            if duration <= short_window:
                add("INTENSITY_SPIKE", "review", "A large annotated intensity change occurs over a short transition window.", {
                    "from_beat": transition["from_beat"], "to_beat": transition["to_beat"],
                    "intensity_delta": transition["intensity_delta"], "start_interval_seconds": round(duration, 3)
                })
    max_value = max(b["intensity"] for b in beats)
    peaks = [b for b in beats if b["intensity"] == max_value]
    peak_window = settings.get("peak_neighbour_window_seconds", 5)
    for a, b in zip(peaks, peaks[1:]):
        distance = b["start_seconds"] - a["end_seconds"]
        if distance <= peak_window:
            add("REPEATED_PEAKS", "review", "Several nearby beats share the maximum annotated intensity.", {
                "peak_beats": [a["id"], b["id"]], "distance_seconds": round(max(0, distance), 3)
            })
    for beat in beats:
        if not beat.get("performance"):
            add("UNANNOTATED_PERFORMANCE", "info", "No performance cue is supplied for this beat; check whether one is relevant.", {"beat_id": beat["id"]})
        if beat.get("audiovisual_relationship") == "counterpoint":
            add("AUDIOVISUAL_COUNTERPOINT", "info", "Picture and sound are explicitly annotated as counterpoint; confirm that the relationship is intentional.", {"beat_id": beat["id"]})
    return findings
