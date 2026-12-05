"""Lossless keyframe-aligned MP4 splitting with measured part reports."""
from __future__ import annotations

import json
import math
import tempfile
from pathlib import Path
from typing import Any

from .errors import RenderError
from .ffmpeg import binary, ensure_new_output, run


def _duration(source: Path) -> float:
    result = run([binary("ffprobe"), "-v", "error", "-show_entries", "format=duration",
                  "-of", "default=noprint_wrappers=1:nokey=1", str(source)])
    value = float(result.stdout.strip())
    if not math.isfinite(value) or value <= 0:
        raise RenderError("Could not determine a valid source duration")
    return value


def split_lossless(source: str | Path, *, max_size_bytes: int = 29_000_000) -> dict[str, Any]:
    """Split by stream-copy at available keyframes; output sizes are measured.

    Keyframe placement means part durations and sizes are approximate, not exactly
    equal. If a segment exceeds the requested cap, the target segment duration is
    reduced and the segmentation is retried.
    """
    src = Path(source).expanduser().resolve()
    if not src.is_file():
        raise RenderError(f"Source media does not exist: {src}")
    if max_size_bytes < 1024:
        raise ValueError("max_size_bytes must be at least 1024")
    base = ensure_new_output(src.with_name(src.stem + "_parts") / src.name, [src])
    base.parent.mkdir(parents=True, exist_ok=True)
    size = src.stat().st_size
    if size <= max_size_bytes:
        return {"source": str(src), "max_size_bytes": max_size_bytes, "parts": [],
                "already_within_limit": True, "lossless_stream_copy": True}
    duration = _duration(src)
    target_time = max(0.25, duration * max_size_bytes / size * 0.92)
    with tempfile.TemporaryDirectory(prefix="omniedit-split-") as temp:
        temp_path = Path(temp)
        generated = []
        for attempt in range(8):
            for old in generated:
                old.unlink(missing_ok=True)
            pattern = str(temp_path / "segment_%04d.mp4")
            run([binary("ffmpeg"), "-nostdin", "-hide_banner", "-y", "-i", str(src),
                 "-map", "0", "-c", "copy", "-f", "segment", "-segment_time",
                 f"{target_time:.6f}", "-reset_timestamps", "1", "-segment_format", "mp4",
                 "-segment_format_options", "movflags=+faststart", pattern])
            generated = sorted(temp_path.glob("segment_*.mp4"))
            if not generated:
                raise RenderError("FFmpeg did not produce any split segments")
            if all(p.stat().st_size <= max_size_bytes for p in generated):
                break
            target_time *= 0.65
        else:
            raise RenderError("Could not satisfy size limit after 8 keyframe-aligned attempts")
        reports = []
        for i, part in enumerate(generated):
            name = src.name if i == 0 else f"{src.stem}{i+1}{src.suffix}"
            destination = base.parent / name
            if destination.exists():
                raise RenderError(f"Refusing to overwrite existing part: {destination}")
            destination.write_bytes(part.read_bytes())
            probe = run([binary("ffprobe"), "-v", "error", "-show_entries", "format=duration",
                         "-of", "default=noprint_wrappers=1:nokey=1", str(destination)])
            reports.append({"path": str(destination), "size_bytes": destination.stat().st_size,
                            "duration_seconds": float(probe.stdout.strip())})
    return {"source": str(src), "max_size_bytes": max_size_bytes, "parts": reports,
            "part_count": len(reports), "lossless_stream_copy": True,
            "exactly_equal": False,
            "note": "Cuts align to available keyframes; actual part sizes and durations are measured and may differ."}
