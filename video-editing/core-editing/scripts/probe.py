"""FFprobe wrapper and normalisation of its JSON into plain facts."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


def probe(path: Path, executable: str = "ffprobe", timeout: float = 30) -> dict[str, Any]:
    binary = shutil.which(executable)
    if not binary:
        raise RuntimeError(f"{executable} not found. Install FFmpeg/FFprobe or use --no-probe.")
    cmd = [binary, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"FFprobe timed out after {timeout:g}s") from exc
    except OSError as exc:
        raise RuntimeError(f"Could not start FFprobe: {exc}") from exc
    if result.returncode:
        raise RuntimeError(f"FFprobe exit {result.returncode}: {result.stderr.strip()[-1500:]}")
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"FFprobe returned invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError("FFprobe JSON root must be an object")
    return data


def _fraction(value: Any) -> float | None:
    try:
        a, b = str(value).split("/", 1)
        a, b = float(a), float(b)
        return a / b if b else None
    except (ValueError, TypeError):
        try:
            return float(value)
        except (ValueError, TypeError):
            return None


def _float(value: Any) -> float | None:
    try:
        v = float(value)
        return v if v == v and abs(v) != float("inf") else None
    except (TypeError, ValueError):
        return None


def _rotation(stream: dict) -> float | None:
    tags = stream.get("tags") or {}
    if "rotate" in tags:
        return _float(tags["rotate"])
    for side in stream.get("side_data_list") or []:
        if isinstance(side, dict) and "rotation" in side:
            return _float(side["rotation"])
    return None


def _bit_depth(stream: dict) -> int | None:
    raw = stream.get("bits_per_raw_sample")
    if raw not in (None, "N/A"):
        try:
            return int(raw)
        except (TypeError, ValueError):
            pass
    pix = str(stream.get("pix_fmt") or "")
    for depth in (16, 14, 12, 10, 9):
        if f"p{depth}" in pix or f"{depth}le" in pix or f"{depth}be" in pix:
            return depth
    return 8 if pix else None


def summarise(meta: dict[str, Any]) -> dict[str, Any]:
    """Return {'duration', 'container', 'video': first video stream facts or None, 'audio': ..., counts}."""
    fmt = meta.get("format") if isinstance(meta.get("format"), dict) else {}
    streams = [s for s in (meta.get("streams") or []) if isinstance(s, dict)]
    videos = [s for s in streams if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")]
    audios = [s for s in streams if s.get("codec_type") == "audio"]
    v = videos[0] if videos else None
    a = audios[0] if audios else None
    video = None
    if v:
        video = {
            "codec": v.get("codec_name"), "width": v.get("width"), "height": v.get("height"),
            "pix_fmt": v.get("pix_fmt"), "avg_fps": _fraction(v.get("avg_frame_rate")),
            "nominal_fps": _fraction(v.get("r_frame_rate")), "field_order": v.get("field_order"),
            "sar": v.get("sample_aspect_ratio"), "rotation": _rotation(v), "bit_depth": _bit_depth(v),
            "color_range": v.get("color_range"), "color_space": v.get("color_space"),
            "color_primaries": v.get("color_primaries"), "color_transfer": v.get("color_transfer"),
        }
    audio = None
    if a:
        audio = {"codec": a.get("codec_name"), "sample_rate": _float(a.get("sample_rate")),
                 "channels": a.get("channels")}
    return {"duration": _float(fmt.get("duration")), "container": fmt.get("format_name"),
            "stream_count": len(streams), "video_streams": len(videos), "audio_streams": len(audios),
            "video": video, "audio": audio}
