"""Audio as pictures and numbers: waveform, spectrograms, loudness and a per-second level line."""
from __future__ import annotations

import math
import re
import tempfile
from pathlib import Path
from typing import Any

from .errors import AnalysisError
from .ffrun import run

FLOOR_DB = -120.0
_LOUDNESS = {
    "integrated_lufs": re.compile(r"Integrated loudness:\s*\n\s*I:\s*(-?[0-9.]+|-?inf)\s*LUFS", re.IGNORECASE),
    "loudness_range_lu": re.compile(r"Loudness range:\s*\n\s*LRA:\s*([0-9.]+)\s*LU", re.IGNORECASE),
    "true_peak_dbtp": re.compile(r"True peak:\s*\n\s*Peak:\s*(-?[0-9.]+|-?inf)\s*dBFS", re.IGNORECASE),
}


def _number(text: str) -> float | None:
    value = float(text)
    return value if math.isfinite(value) else None


def waveform(source: Path, out: Path, *, width: int = 1600, height: int = 240, timeout: float = 180.0) -> None:
    """One picture of the whole soundtrack; quiet and loud passages are visible at a glance."""
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["-i", str(source), "-filter_complex",
         f"aformat=channel_layouts=mono,showwavespic=s={width}x{height}:colors=white",
         "-frames:v", "1", str(out)], timeout=timeout, what="waveform picture")


def spectrograms(source: Path, duration: float, out_dir: Path, *, span: float = 30.0,
                 max_images: int = 12, width: int = 1200, height: int = 400,
                 timeout: float = 180.0) -> list[dict[str, Any]]:
    """Spectrogram pictures of consecutive spans; the span widens so there are at most ``max_images``."""
    out_dir.mkdir(parents=True, exist_ok=True)
    span = max(span, math.ceil(duration / max_images))
    items = []
    for number, start in enumerate(range(0, max(1, math.ceil(duration)), int(span)), 1):
        end = min(duration, start + span)
        if end - start < 0.2:
            break
        name = f"spectrogram_{number:03d}.png"
        args = ["-ss", f"{start:.3f}", "-t", f"{end - start:.3f}", "-i", str(source), "-lavfi"]
        size = f"s={width}x{height}"
        ladder = ((f"showspectrumpic={size}:legend=1:fscale=log:start=40:stop=16000:drange=90:limit=0", True, True),
                  (f"showspectrumpic={size}:legend=1", True, False),
                  (f"showspectrumpic={size}:legend=0", False, False))
        for index, (expression, legend, log_scale) in enumerate(ladder):
            try:
                run([*args, expression, "-frames:v", "1", str(out_dir / name)], timeout=timeout, what="spectrogram")
                break
            except AnalysisError:
                if index == len(ladder) - 1:
                    raise
        items.append({"file": f"audio/{name}", "start_seconds": round(start, 3), "end_seconds": round(end, 3),
                      "frequency_axis_drawn": legend,
                      "frequency_scale": "log 40-16000 Hz" if log_scale else "linear"})
    return items


def loudness(source: Path, *, timeout: float = 240.0) -> dict[str, float | None]:
    """EBU R128 integrated loudness, loudness range and true peak."""
    log = run(["-i", str(source), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
              timeout=timeout, what="loudness scan")
    out: dict[str, float | None] = {}
    for key, pattern in _LOUDNESS.items():
        match = pattern.search(log)
        out[key] = _number(match.group(1)) if match else None
    return out


def level_timeline(source: Path, duration: float, *, timeout: float = 240.0) -> list[dict[str, float]]:
    """RMS level in dBFS for each whole second; digital silence reads -120."""
    with tempfile.TemporaryDirectory(prefix="omniedit-levels-") as tmp:
        report = Path(tmp) / "rms.txt"
        run(["-i", str(source), "-vn", "-af",
             "aresample=16000,asetnsamples=n=16000:p=0,astats=metadata=1:reset=1,"
             f"ametadata=print:key=lavfi.astats.Overall.RMS_level:file={report.as_posix()}",
             "-f", "null", "-"], timeout=timeout, what="level scan")
        text = report.read_text(encoding="utf-8", errors="replace") if report.exists() else ""
    points, current = [], None
    for line in text.splitlines():
        if line.startswith("frame:"):
            match = re.search(r"pts_time:([0-9.]+)", line)
            current = float(match.group(1)) if match else None
        elif "RMS_level=" in line and current is not None:
            raw = line.split("=", 1)[1].strip()
            try:
                value = float(raw)
            except ValueError:
                continue
            points.append({"time_seconds": round(current, 3),
                           "rms_dbfs": round(value if math.isfinite(value) else FLOOR_DB, 2)})
    # FFmpeg flushes a final window; ignore a trailing sliver shorter than a quarter second.
    return [p for p in points if p["time_seconds"] <= duration - 0.25]


def level_jumps(timeline: list[dict[str, float]], *, jump_db: float = 6.0, floor_db: float = -80.0) -> list[dict[str, float]]:
    """Seconds where the level changes by ``jump_db`` or more (not counting changes inside near-silence)."""
    jumps = []
    for before, after in zip(timeline, timeline[1:]):
        if max(before["rms_dbfs"], after["rms_dbfs"]) <= floor_db:
            continue
        delta = after["rms_dbfs"] - before["rms_dbfs"]
        if abs(delta) >= jump_db:
            jumps.append({"time_seconds": after["time_seconds"], "from_dbfs": before["rms_dbfs"],
                          "to_dbfs": after["rms_dbfs"], "delta_db": round(delta, 2)})
    return jumps
