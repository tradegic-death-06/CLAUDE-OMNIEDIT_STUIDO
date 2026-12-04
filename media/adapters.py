"""Evidence-preserving adapters from media analysis to skill input shapes.

Adapters expose measured values and explicit unknowns. They never infer semantic
content, emotion, action phase, editorial intent or a recommended cut.
"""
from __future__ import annotations
from typing import Any

def scene_timeline(evidence: dict[str, Any], *, title: str = "Media scene candidates") -> dict[str, Any]:
    probe = evidence.get("probe", {})
    duration = probe.get("duration_seconds")
    cuts = evidence.get("scene_analysis") or {}
    times = [float(row["time_seconds"]) for row in cuts.get("cuts", []) if isinstance(row, dict) and isinstance(row.get("time_seconds"), (int, float))]
    times = sorted(set(x for x in times if x > 0 and (duration is None or x < duration)))
    boundaries = [0.0] + times + ([float(duration)] if isinstance(duration, (int, float)) and duration > 0 else [])
    shots = []
    for index, (start, end) in enumerate(zip(boundaries, boundaries[1:]), 1):
        if end > start:
            shots.append({"id": f"scene-{index:04d}", "start": start, "end": end,
                          "features": {"source": "ffmpeg_scene_detection", "semantic_content": None}})
    return {"title": title, "duration": duration, "frame_rate": _frame_rate(probe),
            "shots": shots, "transitions": [], "metadata": {"origin": "media-evidence-adapter", "scene_boundary_count": len(times)}}

def pacing_annotations(evidence: dict[str, Any]) -> dict[str, Any]:
    timeline = scene_timeline(evidence)
    shots = timeline["shots"]
    durations = [round(x["end"] - x["start"], 6) for x in shots]
    intervals = [round(b["start"] - a["start"], 6) for a, b in zip(shots, shots[1:])]
    return {"shot_durations_seconds": durations, "cut_intervals_seconds": intervals,
            "mean_shot_duration_seconds": sum(durations)/len(durations) if durations else None,
            "audio_tempo_estimate_bpm": (evidence.get("audio_analysis") or {}).get("tempo_estimate_bpm"),
            "evidence_source": "measured_media", "interpretation": "Tempo and pacing meaning require editorial review."}

def match_annotations(evidence: dict[str, Any]) -> list[dict[str, Any]]:
    visual = evidence.get("visual_analysis") or {}
    samples = visual.get("samples", [])
    return [{"time_seconds": row.get("time_seconds"),
             "features": {"mean_luminance": row.get("mean_luminance"),
                          "luminance_stddev": row.get("luminance_stddev"),
                          "saturation_mean": row.get("saturation_mean"),
                          "hue_histogram_12": row.get("hue_histogram_12"),
                          "semantic_tags": None}}
            for row in samples]

def audio_annotations(evidence: dict[str, Any]) -> dict[str, Any]:
    audio = evidence.get("audio_analysis") or {}
    return {"rms_dbfs": audio.get("rms_dbfs"), "peak_dbfs": audio.get("peak_dbfs"),
            "silence_regions": audio.get("silence_regions", []),
            "tempo_estimate_bpm": audio.get("tempo_estimate_bpm"),
            "onset_count": audio.get("onset_count"),
            "limitations": audio.get("limitations", [])}

def motion_annotations(evidence: dict[str, Any]) -> list[dict[str, Any]]:
    motion = evidence.get("motion_analysis") or {}
    return [{"time_seconds": row.get("time_seconds"),
             "optical_flow_mean_magnitude": row.get("mean_magnitude_px"),
             "optical_flow_p95_magnitude": row.get("p95_magnitude_px"),
             "action_phase": None}
            for row in motion.get("samples", [])]

def skill_evidence(evidence: dict[str, Any]) -> dict[str, Any]:
    """Produce measured evidence packets for seven consuming skills."""
    return {
        "core-editing": {"probe": evidence.get("probe"), "scene_count": len((evidence.get("scene_analysis") or {}).get("cuts", []))},
        "pacing-and-rhythm": pacing_annotations(evidence),
        "match-cut": {"visual_samples": match_annotations(evidence)},
        "smash-cut": {"audio": audio_annotations(evidence), "scene_timeline": scene_timeline(evidence)},
        "cutting-on-action": {"motion_samples": motion_annotations(evidence), "action_phase_inferred": False},
        "j-cut-l-cut": {"audio": audio_annotations(evidence), "audio_video_offsets": _stream_offsets(evidence)},
        "emotional-beat-building": {"audio_dynamics": audio_annotations(evidence), "emotion_inferred": False},
    }

def _frame_rate(probe: dict[str, Any]):
    streams = probe.get("video_streams", [])
    if not streams:
        return None
    raw = streams[0].get("avg_frame_rate")
    try:
        numerator, denominator = str(raw).split("/", 1)
        return float(numerator) / float(denominator) if float(denominator) else None
    except (TypeError, ValueError, ZeroDivisionError):
        return None

def _stream_offsets(evidence: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for stream in (evidence.get("probe") or {}).get("streams", []):
        if stream.get("codec_type") in {"audio", "video"}:
            rows.append({"stream_index": stream.get("index"), "type": stream.get("codec_type"),
                         "start_time_seconds": stream.get("start_time")})
    return rows
