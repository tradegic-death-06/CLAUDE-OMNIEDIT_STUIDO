"""Top-level emotional sequence analysis orchestration."""
from __future__ import annotations
import math
from .beat_engine import normalize_beats, normalize_sections
from .intensity_engine import analyze_intensity
from .emotion_transition_engine import analyze_transitions
from .performance_emotion_engine import analyze_performance
from .audiovisual_emotion_engine import analyze_audiovisual
from .progression_engine import analyze_progression
from .diagnostics_engine import diagnose
from .recommendation_engine import build_recommendations

def _validate_profiles(profiles: dict | None) -> dict:
    if profiles is None: return {}
    if not isinstance(profiles, dict): raise ValueError("Emotion profiles must be a JSON object.")
    normalized = {}
    for label, profile in profiles.items():
        if not isinstance(label, str) or not label.strip() or not isinstance(profile, dict):
            raise ValueError("Each emotion profile needs a non-empty label and an object.")
        if set(profile) != {"valence", "arousal"}:
            raise ValueError(f"Profile {label!r} must define valence and arousal only.")
        for axis in ("valence", "arousal"):
            value = profile[axis]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not -1 <= value <= 1:
                raise ValueError(f"Profile {label!r} {axis} must be between -1 and 1.")
        normalized[label.casefold()] = {k: float(v) for k, v in profile.items()}
    return normalized

def analyze_project(project: dict, profiles: dict | None = None, settings: dict | None = None) -> dict:
    beats = normalize_beats(project)
    sections = normalize_sections(project)
    profile_data = _validate_profiles(profiles if profiles is not None else project.get("emotion_profiles", {}))
    if settings is not None and not isinstance(settings, dict):
        raise ValueError("Diagnostic settings must be a JSON object.")
    transitions = analyze_transitions(beats, profile_data)
    intensity = analyze_intensity(beats, float(project["duration_seconds"]))
    findings = diagnose(project, beats, transitions, settings or {})
    section_reports = []
    for section in sections:
        contained = [b["id"] for b in beats if b["start_seconds"] < section["end_seconds"] and b["end_seconds"] > section["start_seconds"]]
        section_reports.append({**section, "beat_ids": contained})
    return {
        "report_version": "1.1", "title": project["title"],
        "duration_seconds": float(project["duration_seconds"]), "beat_count": len(beats),
        "beats": beats, "sections": section_reports,
        "progression": analyze_progression(beats, transitions),
        "transitions": transitions, "intensity": intensity,
        "performance_review": analyze_performance(beats),
        "audiovisual_review": analyze_audiovisual(beats),
        "findings": findings, "recommendations": build_recommendations(findings),
        "limitations": [
            "Emotion labels, narrative functions and intensity values are human-authored editorial annotations.",
            "Configured valence/arousal profiles are coarse editorial descriptors, not universal psychological measurements.",
            "The toolkit does not inspect media, infer internal states or predict audience response.",
            "Findings are review prompts, not automatic edit decisions."
        ]
    }
