"""End-to-end J-cut/L-cut analysis for supplied editorial timeline annotations."""
from __future__ import annotations
import math
from .timeline_engine import normalize_project
from .bridge_engine import analyze_bridges
from .diagnostics_engine import diagnose
from .recommendation_engine import build_recommendations

DEFAULT_SETTINGS = {"picture_cut_tolerance_seconds": 0.001,
                    "minimum_bridge_review_seconds": 0.08,
                    "long_bridge_review_seconds": 4.0,
                    "dialogue_overlap_review": True}

def analyze_project(project: dict, settings: dict | None = None) -> dict:
    normalized = normalize_project(project)
    if settings is not None and not isinstance(settings, dict):
        raise ValueError("settings must be an object.")
    unknown = set(settings or {}) - set(DEFAULT_SETTINGS)
    if unknown:
        raise ValueError(f"Unknown analysis setting(s): {', '.join(sorted(unknown))}.")
    cfg = {**DEFAULT_SETTINGS, **(settings or {})}
    for key in ("picture_cut_tolerance_seconds", "minimum_bridge_review_seconds", "long_bridge_review_seconds"):
        value = cfg[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{key} must be a finite non-negative number.")
    if not isinstance(cfg["dialogue_overlap_review"], bool):
        raise ValueError("dialogue_overlap_review must be boolean.")
    transitions = analyze_bridges(normalized, cfg)
    findings = diagnose(normalized, transitions, cfg)
    counts = {"J": 0, "L": 0, "J+L": 0, "NONE": 0, "NON_CONTIGUOUS": 0}
    for item in transitions:
        key = item["classification"] if item["picture_boundary_is_contiguous"] else "NON_CONTIGUOUS"
        counts[key] += 1
    return {
        "report_version": "1.0",
        "title": normalized["title"],
        "duration_seconds": normalized["duration_seconds"],
        "frame_rate": normalized["frame_rate"],
        "shot_count": len(normalized["shots"]),
        "audio_segment_count": len(normalized["audio_segments"]),
        "transition_count": len(transitions),
        "classification_counts": counts,
        "transitions": transitions,
        "findings": findings,
        "recommendations": build_recommendations(transitions, findings),
        "analysis_settings": cfg,
        "limitations": [
            "Classification depends on supplied audio-to-picture source_shot_id annotations; the toolkit does not listen to or inspect media.",
            "A J-cut is classified only when incoming-shot audio starts before and continues after the picture cut.",
            "An L-cut is classified only when outgoing-shot audio starts before and continues after the picture cut.",
            "Unattributed music, ambience, voiceover or sound effects are not assumed to be J-cuts or L-cuts.",
            "The toolkit models one ordered picture lane; overlapping picture clips and dissolves are outside this version's automatic classification.",
            "Frame counts are rounded from the supplied frame rate; the input timestamps remain the authoritative decimal-second values.",
            "Diagnostics are review prompts. They do not measure loudness, intelligibility, emotional effect or artistic quality."
        ]
    }
