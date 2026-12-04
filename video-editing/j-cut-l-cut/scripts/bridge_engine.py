"""Classify prelaps and postlaps from explicit audio-to-picture provenance."""
from __future__ import annotations

from omniedit_common.timeline import seconds_to_frames, frames_to_seconds

def _frame_metrics(seconds: float, fps: float | None) -> dict:
    result = {"duration_seconds": round(seconds, 6), "duration_ms": round(seconds*1000, 3)}
    if fps:
        frames = seconds_to_frames(seconds, fps, rounding="nearest_even")
        quantized_seconds = frames_to_seconds(frames, fps)
        result.update({"duration_frames": frames,
                       "frame_quantization_error_ms": round((quantized_seconds-seconds)*1000, 3)})
    return result

def analyze_bridges(project: dict, settings: dict | None = None) -> list[dict]:
    settings = settings or {}
    tolerance = float(settings.get("picture_cut_tolerance_seconds", 0.001))
    shots, audio = project["shots"], project["audio_segments"]
    reports = []
    for outgoing, incoming in zip(shots, shots[1:]):
        cut = incoming["start_seconds"]
        picture_delta = incoming["start_seconds"] - outgoing["end_seconds"]
        adjacent = abs(picture_delta) <= tolerance
        j_cuts, l_cuts, other = [], [], []
        prelap_only = []
        if adjacent:
            for segment in audio:
                start, end = segment["start_seconds"], segment["end_seconds"]
                crosses = start < cut - 1e-9 and end > cut + 1e-9
                scene_match_is_unambiguous = (
                    outgoing.get("scene_id") is not None and incoming.get("scene_id") is not None
                    and outgoing.get("scene_id") != incoming.get("scene_id")
                )
                incoming_source = (
                    segment["source_shot_id"] == incoming["id"]
                    or (scene_match_is_unambiguous and segment.get("source_scene_id") == incoming.get("scene_id"))
                )
                outgoing_source = (
                    segment["source_shot_id"] == outgoing["id"]
                    or (scene_match_is_unambiguous and segment.get("source_scene_id") == outgoing.get("scene_id"))
                )
                if incoming_source and crosses:
                    lead = cut-start
                    item = {"audio_segment_id": segment["id"], "source_shot_id": segment["source_shot_id"],
                            "source_scene_id": segment.get("source_scene_id"), "role": segment["role"], "track_id": segment["track_id"],
                            "lead": _frame_metrics(lead, project["frame_rate"]),
                            "post_cut_continuation": _frame_metrics(end-cut, project["frame_rate"]),
                            "available_preroll_seconds": segment.get("available_preroll_seconds"),
                            "fade_in_seconds": segment.get("fade_in_seconds"), "fade_out_seconds": segment.get("fade_out_seconds"),
                            "handle_sufficient": (None if "available_preroll_seconds" not in segment
                                else segment["available_preroll_seconds"] + 1e-9 >= lead)}
                    j_cuts.append(item)
                elif outgoing_source and crosses:
                    lag = end-cut
                    item = {"audio_segment_id": segment["id"], "source_shot_id": segment["source_shot_id"],
                            "source_scene_id": segment.get("source_scene_id"), "role": segment["role"], "track_id": segment["track_id"],
                            "pre_cut_duration": _frame_metrics(cut-start, project["frame_rate"]),
                            "lag": _frame_metrics(lag, project["frame_rate"]),
                            "available_postroll_seconds": segment.get("available_postroll_seconds"),
                            "fade_in_seconds": segment.get("fade_in_seconds"), "fade_out_seconds": segment.get("fade_out_seconds"),
                            "handle_sufficient": (None if "available_postroll_seconds" not in segment
                                else segment["available_postroll_seconds"] + 1e-9 >= lag)}
                    l_cuts.append(item)
                elif crosses:
                    item = {"audio_segment_id": segment["id"], "source_shot_id": segment["source_shot_id"],
                            "source_scene_id": segment.get("source_scene_id"), "role": segment["role"], "track_id": segment["track_id"],
                            "overlap": _frame_metrics(min(end-cut, cut-start), project["frame_rate"])}
                    other.append(item)
                elif incoming_source and start < cut - 1e-9 and end <= cut + 1e-9:
                    prelap_only.append(segment["id"])
        kind = "J+L" if j_cuts and l_cuts else "J" if j_cuts else "L" if l_cuts else "NONE"
        reports.append({
            "transition_id": f"{outgoing['id']}__to__{incoming['id']}",
            "outgoing_shot_id": outgoing["id"], "incoming_shot_id": incoming["id"],
            "picture_cut_seconds": cut, "picture_boundary_delta_seconds": round(picture_delta, 6),
            "picture_boundary_is_contiguous": adjacent, "classification": kind,
            "j_cuts": j_cuts, "l_cuts": l_cuts, "other_audio_bridges": other,
            "incoming_audio_prelap_not_crossing_cut": prelap_only
        })
    return reports
