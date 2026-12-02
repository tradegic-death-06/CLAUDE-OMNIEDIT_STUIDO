"""Evidence-linked diagnostics; findings are review prompts, never automatic edit orders."""
from __future__ import annotations
import math
DEFAULTS = {
    "minimum_gap_review_seconds": 0.5, "intensity_spike_delta": 4,
    "short_transition_window_seconds": 3, "peak_neighbour_window_seconds": 5,
    "minimum_annotation_coverage_ratio": 0.65, "high_intensity_threshold": 7,
    "minimum_profile_valence_shift": 0.8
}
def diagnose(project: dict, beats: list[dict], transitions: list[dict], settings: dict) -> list[dict]:
    cfg = {**DEFAULTS, **(settings or {})}
    for key, value in cfg.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f"Diagnostic setting {key} must be a finite non-negative number.")
    if cfg["minimum_annotation_coverage_ratio"] > 1:
        raise ValueError("minimum_annotation_coverage_ratio cannot exceed 1.")
    findings = []
    def add(code, severity, message, evidence):
        findings.append({"code": code, "severity": severity, "message": message, "evidence": evidence})
    by_id = {b["id"]: b for b in beats}
    for left, right in zip(beats, beats[1:]):
        gap = round(right["start_seconds"] - left["end_seconds"], 3)
        if gap > 0 and gap >= cfg["minimum_gap_review_seconds"]:
            add("EMOTIONAL_GAP", "review", "An interval between annotated beats has no declared emotional beat.", {
                "after_beat": left["id"], "before_beat": right["id"], "gap_seconds": gap})
    for transition in transitions:
        left, right = by_id[transition["from_beat"]], by_id[transition["to_beat"]]
        if (transition["emotions_leaving"] or transition["emotions_entering"]) and not transition["transition_rationale"]:
            add("UNEXPLAINED_EMOTIONAL_REVERSAL", "review", "The declared emotion set changes without a supplied transition rationale.", {
                "from_beat": left["id"], "to_beat": right["id"],
                "emotions_leaving": transition["emotions_leaving"], "emotions_entering": transition["emotions_entering"]})
        interval = right["start_seconds"] - left["start_seconds"]
        if abs(transition["intensity_delta"]) >= cfg["intensity_spike_delta"] and interval <= cfg["short_transition_window_seconds"]:
            add("INTENSITY_SPIKE", "review", "A large annotated intensity change occurs over a short onset interval.", {
                "from_beat": left["id"], "to_beat": right["id"],
                "intensity_delta": transition["intensity_delta"], "onset_interval_seconds": round(interval, 3)})
        shift = transition.get("profile_shift")
        if shift and abs(shift["valence_delta"]) >= cfg["minimum_profile_valence_shift"]:
            add("VALENCE_REVERSAL", "info", "The configured emotion profiles indicate a substantial valence change; check whether the contrast is intended.", {
                "from_beat": left["id"], "to_beat": right["id"], "valence_delta": shift["valence_delta"]})
    duration = float(project["duration_seconds"])
    covered = sum(b["duration_seconds"] for b in beats)
    coverage = covered / duration
    if coverage < cfg["minimum_annotation_coverage_ratio"]:
        add("LOW_ANNOTATION_COVERAGE", "info", "A substantial portion of the sequence has no emotional beat annotation.", {
            "coverage_ratio": round(coverage, 4), "unannotated_duration_seconds": round(duration - covered, 3),
            "threshold": cfg["minimum_annotation_coverage_ratio"]})
    max_value = max(b["intensity"] for b in beats)
    peaks = [b for b in beats if b["intensity"] == max_value]
    for first, second in zip(peaks, peaks[1:]):
        distance = second["start_seconds"] - first["end_seconds"]
        if distance <= cfg["peak_neighbour_window_seconds"]:
            add("REPEATED_PEAKS", "review", "Nearby beats share the maximum annotated intensity.", {
                "peak_beats": [first["id"], second["id"]], "distance_seconds": round(max(0, distance), 3)})
    if len(beats) >= 3 and len({b["intensity"] for b in beats}) == 1 and len({tuple(b["emotions"]) for b in beats}) > 1:
        add("FLAT_INTENSITY_WITH_MOOD_CHANGES", "info", "Emotion labels change while every beat has identical intensity; verify that the scale is being used independently of emotion identity.", {
            "beat_ids": [b["id"] for b in beats], "intensity": beats[0]["intensity"]})
    resolution = project.get("intended_resolution")
    if isinstance(resolution, str) and resolution in {"release", "resolved"} and beats[-1]["intensity"] >= cfg["high_intensity_threshold"]:
        add("ENDING_WITHOUT_ANNOTATED_RELEASE", "review", "The declared ending intention is resolved/release, but the final beat remains highly intense.", {
            "final_beat": beats[-1]["id"], "final_intensity": beats[-1]["intensity"], "intended_resolution": resolution})
    for beat in beats:
        if not beat.get("performance"):
            add("UNANNOTATED_PERFORMANCE", "info", "No performance cue is supplied; check whether one is relevant. Absence of metadata does not prove absence of performance.", {"beat_id": beat["id"]})
        if beat.get("audiovisual_relationship") == "counterpoint":
            add("AUDIOVISUAL_COUNTERPOINT", "info", "Picture and sound are explicitly annotated as counterpoint; confirm that the relationship is intentional.", {"beat_id": beat["id"]})
    return findings
