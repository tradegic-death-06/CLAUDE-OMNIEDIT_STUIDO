"""Safe FFprobe wrapper and normalized stream metadata."""
from __future__ import annotations
import json
import math
import shutil
import subprocess
from pathlib import Path
from typing import Any
from .errors import DependencyError, ProbeError

def _binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise DependencyError(f"{name} was not found; install FFmpeg/FFprobe and ensure it is on PATH")
    return path

def probe_media(path: str | Path, *, executable: str = "ffprobe", timeout: float = 45.0) -> dict[str, Any]:
    source = Path(path)
    if not source.is_file():
        raise ProbeError(f"Media file does not exist: {source}")
    if timeout <= 0 or not math.isfinite(timeout):
        raise ValueError("timeout must be a positive finite number")
    command = [_binary(executable), "-v", "error", "-show_format", "-show_streams", "-of", "json", str(source)]
    try:
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise ProbeError(f"FFprobe timed out after {timeout:g}s") from exc
    except OSError as exc:
        raise ProbeError(f"Could not start FFprobe: {exc}") from exc
    if result.returncode:
        raise ProbeError(f"FFprobe exited {result.returncode}: {result.stderr.strip()[-2000:]}")
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ProbeError(f"FFprobe returned invalid JSON: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("streams", []), list):
        raise ProbeError("FFprobe response has an invalid structure")
    fmt = payload.get("format") if isinstance(payload.get("format"), dict) else {}
    streams = []
    for raw in payload.get("streams", []):
        if not isinstance(raw, dict):
            continue
        item = {key: raw.get(key) for key in (
            "index", "codec_type", "codec_name", "profile", "width", "height",
            "sample_rate", "channels", "channel_layout", "pix_fmt", "sample_fmt",
            "avg_frame_rate", "r_frame_rate", "time_base", "start_time", "duration",
            "bit_rate", "nb_frames"
        ) if raw.get(key) is not None}
        streams.append(item)
    duration = _finite_float(fmt.get("duration"))
    size = _finite_int(fmt.get("size"))
    return {
        "path": str(source.resolve()),
        "format": fmt.get("format_name"),
        "duration_seconds": duration,
        "size_bytes": size,
        "bit_rate": _finite_int(fmt.get("bit_rate")),
        "start_time_seconds": _finite_float(fmt.get("start_time")),
        "streams": streams,
        "video_streams": [x for x in streams if x.get("codec_type") == "video"],
        "audio_streams": [x for x in streams if x.get("codec_type") == "audio"],
        "raw_format": fmt,
    }

def _finite_float(value):
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None

def _finite_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
