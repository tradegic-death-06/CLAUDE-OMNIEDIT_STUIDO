"""FFmpeg scene-change detection with timestamped, thresholded candidates."""
from __future__ import annotations
import math
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any
from .errors import DependencyError, AnalysisError

_TIME = re.compile(r"pts_time:([0-9]+(?:\.[0-9]+)?)")
_SCORE = re.compile(r"lavfi\.scene_score=([0-9]+(?:\.[0-9]+)?)")

def detect_scenes(path: str | Path, *, threshold: float = 0.30,
                  min_interval_seconds: float = 0.25, timeout: float = 180.0,
                  executable: str = "ffmpeg") -> dict[str, Any]:
    source = Path(path)
    if not source.is_file():
        raise AnalysisError(f"Media file does not exist: {source}")
    if not 0.0 < threshold <= 1.0 or not math.isfinite(threshold):
        raise ValueError("threshold must be in (0, 1]")
    if min_interval_seconds < 0 or not math.isfinite(min_interval_seconds):
        raise ValueError("min_interval_seconds must be finite and non-negative")
    binary = shutil.which(executable)
    if not binary:
        raise DependencyError(f"{executable} was not found; install FFmpeg")
    filter_expr = f"select='gt(scene,{threshold:.6f})',metadata=print"
    command = [binary, "-hide_banner", "-nostats", "-i", str(source), "-an",
               "-vf", filter_expr, "-f", "null", "-"]
    try:
        result = subprocess.run(command, capture_output=True, text=True,
                                encoding="utf-8", errors="replace",
                                timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise AnalysisError(f"Scene detection exceeded {timeout:g}s") from exc
    except OSError as exc:
        raise AnalysisError(f"Could not start FFmpeg: {exc}") from exc
    if result.returncode:
        raise AnalysisError(f"FFmpeg scene detection failed: {result.stderr.strip()[-2000:]}")
    text = result.stdout + "\n" + result.stderr
    rows = []
    current_time = None
    current_score = None
    for line in text.splitlines():
        tm = _TIME.search(line)
        sc = _SCORE.search(line)
        if tm:
            current_time = float(tm.group(1))
        if sc:
            current_score = float(sc.group(1))
            if current_time is not None:
                rows.append({"time_seconds": current_time, "score": current_score})
                current_time = None
                current_score = None
    # FFmpeg versions differ in where metadata is printed. Retain timestamp-only
    # selected frames rather than fabricating a score when metadata is unavailable.
    if not rows:
        times = sorted({float(x) for x in _TIME.findall(text)})
        rows = [{"time_seconds": value, "score": None} for value in times]
    filtered = []
    for row in sorted(rows, key=lambda item: item["time_seconds"]):
        if not filtered or row["time_seconds"] - filtered[-1]["time_seconds"] >= min_interval_seconds:
            filtered.append(row)
    return {
        "available": True,
        "method": "ffmpeg_scene_score",
        "threshold": threshold,
        "min_interval_seconds": min_interval_seconds,
        "cuts": filtered,
        "limitations": [
            "Scene scores are visual discontinuity candidates, not guaranteed editorial cuts.",
            "Fast motion, flashes, camera movement and exposure changes can create false positives.",
            "Dissolves and gradual transitions may not produce a single reliable boundary.",
            "Review candidate timestamps in the source media before using them as edit points."
        ]
    }
