"""Post-render integrity report using FFprobe and FFmpeg signal detectors."""
from __future__ import annotations

import json
import math
import re
from fractions import Fraction
from pathlib import Path
from typing import Any

from .ffmpeg import binary, run
from .errors import RenderError


def _rate(value: Any) -> float | None:
    if not isinstance(value, str) or not value or value == "0/0":
        return None
    try:
        rate = float(Fraction(value))
        return rate if rate > 0 else None
    except (ValueError, ZeroDivisionError, OverflowError):
        return None


SILENCE_EVENT_RE = re.compile(
    r"\bsilence_(start|end):\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))"
)


def _parse_silence_intervals(stderr: str, media_duration: float) -> list[dict[str, float]]:
    """Parse FFmpeg silencedetect events and close an unfinished tail at EOF."""
    duration = float(media_duration)
    if not math.isfinite(duration) or duration < 0:
        raise ValueError("media_duration must be a finite non-negative number")
    intervals: list[dict[str, float]] = []
    open_start: float | None = None
    for line in stderr.splitlines():
        match = SILENCE_EVENT_RE.search(line)
        if not match:
            continue
        event, raw_time = match.groups()
        timestamp = float(raw_time)
        if not math.isfinite(timestamp):
            continue
        timestamp = min(duration, max(0.0, timestamp))
        if event == "start":
            if open_start is None:
                open_start = timestamp
        elif open_start is not None:
            end = max(open_start, timestamp)
            if end > open_start:
                intervals.append({"start": open_start, "end": end})
            open_start = None
    if open_start is not None and duration > open_start:
        intervals.append({"start": open_start, "end": duration})
    return intervals


def verify_output(path: str | Path, *, expected_duration: float | None = None,
                  expected_frame_rate: float | None = None,
                  expected_frame_count: int | None = None,
                  av_sync_tolerance: float = 0.15,
                  require_audio: bool = True) -> dict[str, Any]:
    """Measure stream integrity, timing, frame count, black/silence and codecs."""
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
    measured_rate = _rate(videos[0].get("avg_frame_rate") or videos[0].get("r_frame_rate")) if videos else None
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
    silence = (run([binary("ffmpeg"), "-hide_banner", "-i", str(target), "-af",
                    "silencedetect=n=-50dB:d=0.1", "-vn", "-f", "null", "-"])
               if audios else None)
    black_events = [{"start": float(a), "end": float(b)} for a, b in
                    re.findall(r"black_start:([0-9.]+) black_end:([0-9.]+)", black.stderr)]
    silence_events = (_parse_silence_intervals(silence.stderr, fmt_duration)
                      if silence is not None else [])
    if expected_frame_count is None and expected_duration is not None and expected_frame_rate is not None:
        expected_frame_count = round(expected_duration * expected_frame_rate)
    checks = {
        "has_video": bool(videos), "has_audio": bool(audios) or not require_audio,
        "duration_matches_expected": expected_duration is None or abs(fmt_duration - expected_duration) <= max(0.05, av_sync_tolerance),
        "frame_count_matches_expected": expected_frame_count is None or abs(frame_count - expected_frame_count) <= 1,
        "frame_rate_matches_expected": expected_frame_rate is None or (
            measured_rate is not None and abs(measured_rate - expected_frame_rate) <= 0.01),
        "av_start_sync_within_tolerance": av_start_delta is None or av_start_delta <= av_sync_tolerance,
        "av_end_sync_within_tolerance": av_end_delta is None or av_end_delta <= av_sync_tolerance,
        "black_frames_measured": isinstance(black_events, list),
        "silence_measured": isinstance(silence_events, list),
    }
    return {
        "path": str(target), "size_bytes": target.stat().st_size,
        "audio_present": bool(audios),
        "duration_seconds": fmt_duration, "frame_count": frame_count,
        "frame_rate": measured_rate,
        "streams": [{"index": s.get("index"), "codec_type": s.get("codec_type"),
                     "codec_name": s.get("codec_name"), "width": s.get("width"),
                     "height": s.get("height"), "sample_rate": s.get("sample_rate"),
                     "channels": s.get("channels"), "start_time": s.get("start_time"),
                     "duration": s.get("duration")} for s in streams],
        "av_sync": {"start_delta_seconds": av_start_delta, "end_delta_seconds": av_end_delta,
                    "tolerance_seconds": av_sync_tolerance},
        "black_frame_intervals": black_events, "silence_intervals": silence_events,
        "checks": checks, "passed": all(checks.values()),
        "note": "Black-frame and silence intervals are measured and reported, not automatically failed: either may be intentional editorial content.",
    }
