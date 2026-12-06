"""Post-render integrity report using FFprobe and FFmpeg signal detectors."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .ffmpeg import binary, run
from .errors import RenderError


def verify_output(path: str | Path, *, expected_duration: float | None = None,
                  av_sync_tolerance: float = 0.15) -> dict[str, Any]:
    target = Path(path).resolve()
    if not target.is_file():
        raise RenderError(f"Rendered output does not exist: {target}")
    probe = run([binary("ffprobe"), "-v", "error", "-count_frames", "-show_format",
                 "-show_streams", "-of", "json", str(target)])
    data = json.loads(probe.stdout)
    streams = data.get("streams", [])
    videos = [s for s in streams if s.get("codec_type") == "video"]
    audios = [s for s in streams if s.get("codec_type") == "audio"]
    fmt_duration = float(data.get("format", {}).get("duration", 0) or 0)
    frame_count = sum(int(s.get("nb_read_frames") or s.get("nb_frames") or 0) for s in videos)
    starts = [float(s.get("start_time") or 0) for s in videos + audios]
    ends = []
    for stream in videos + audios:
        dur = stream.get("duration")
        if dur is not None:
            ends.append(float(stream.get("start_time") or 0) + float(dur))
    av_start_delta = abs(starts[0] - starts[1]) if videos and audios else None
    av_end_delta = abs(ends[0] - ends[1]) if videos and audios and len(ends) >= 2 else None

    black = run([binary("ffmpeg"), "-hide_banner", "-i", str(target), "-vf",
                 "blackdetect=d=0.05:pix_th=0.10", "-an", "-f", "null", "-"])
    silence = run([binary("ffmpeg"), "-hide_banner", "-i", str(target), "-af",
                   "silencedetect=n=-50dB:d=0.1", "-vn", "-f", "null", "-"])
    black_events = [{"start": float(a), "end": float(b)} for a, b in
                    re.findall(r"black_start:([0-9.]+) black_end:([0-9.]+)", black.stderr)]
    silence_events = [{"start": float(a), "end": float(b)} for a, b in
                      re.findall(r"silence_start:([0-9.]+).*?silence_end:([0-9.]+)", silence.stderr, re.S)]
    checks = {
        "has_video": bool(videos), "has_audio": bool(audios),
        "duration_matches_expected": expected_duration is None or abs(fmt_duration - expected_duration) <= max(0.05, av_sync_tolerance),
        "av_start_sync_within_tolerance": av_start_delta is None or av_start_delta <= av_sync_tolerance,
        "av_end_sync_within_tolerance": av_end_delta is None or av_end_delta <= av_sync_tolerance,
    }
    return {
        "path": str(target), "size_bytes": target.stat().st_size,
        "duration_seconds": fmt_duration, "frame_count": frame_count,
        "streams": [{"index": s.get("index"), "codec_type": s.get("codec_type"),
                     "codec_name": s.get("codec_name"), "width": s.get("width"),
                     "height": s.get("height"), "sample_rate": s.get("sample_rate"),
                     "channels": s.get("channels"), "start_time": s.get("start_time"),
                     "duration": s.get("duration")} for s in streams],
        "av_sync": {"start_delta_seconds": av_start_delta, "end_delta_seconds": av_end_delta,
                    "tolerance_seconds": av_sync_tolerance},
        "black_frame_intervals": black_events, "silence_intervals": silence_events,
        "checks": checks, "passed": all(checks.values()),
        "note": "Black-frame and silence intervals are reported, not automatically failed: either may be intentional editorial content.",
    }
