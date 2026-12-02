"""Top-level emotional sequence analysis orchestration."""
from __future__ import annotations

from .beat_engine import normalize_beats
from .intensity_engine import analyze_intensity
from .emotion_transition_engine import analyze_transitions
from .performance_emotion_engine import analyze_performance
from .audiovisual_emotion_engine import analyze_audiovisual
from .progression_engine import analyze_progression
from .diagnostics_engine import diagnose
from .recommendation_engine import build_recommendations


def analyze_project(project: dict, profiles: dict | None = None, settings: dict | None = None) -> dict:
    beats = normalize_beats(project)
    if profiles is None:
        profiles = project.get("emotion_profiles", {})
    settings = settings or {}
    transitions = analyze_transitions(beats, profiles)
    intensity = analyze_intensity(beats)
    findings = diagnose(project, beats, transitions, settings)
    return {
        "report_version": "1.0",
        "title": project["title"],
        "duration_seconds": float(project["duration_seconds"]),
        "beat_count": len(beats),
        "beats": beats,
        "progression": analyze_progression(beats, transitions),
        "transitions": transitions,
        "intensity": intensity,
        "performance_review": analyze_performance(beats),
        "audiovisual_review": analyze_audiovisual(beats),
        "findings": findings,
        "recommendations": build_recommendations(findings),
        "limitations": [
            "Emotion labels and intensity values are human-authored editorial annotations.",
            "The toolkit does not inspect media, infer internal states or predict audience response.",
            "Findings are review prompts, not automatic edit decisions."
        ]
    }
