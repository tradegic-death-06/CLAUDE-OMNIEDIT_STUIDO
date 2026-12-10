"""Sample timestamps, extract labelled frames and tile them into contact sheets."""
from __future__ import annotations

import math
import shutil
import tempfile
from pathlib import Path
from typing import Any

from .errors import PerceptionError
from .ffrun import run

FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/Library/Fonts/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "C:/Windows/Fonts/arial.ttf",
)


def find_font() -> str | None:
    """First usable font file; paths that would need FFmpeg filter escaping are skipped."""
    for candidate in FONT_CANDIDATES:
        if Path(candidate).is_file() and not any(ch in candidate for ch in ":'\\,"):
            return candidate
    return None


def plan_times(duration: float, *, every: float, max_frames: int, start: float = 0.0,
               end: float | None = None, explicit: list[float] | None = None) -> tuple[list[float], float | None]:
    """Return ``(times, effective_every)``.

    Interval sampling takes the middle of each interval so the first frame is not a
    black lead-in; when the interval count exceeds ``max_frames`` the interval widens.
    Explicit times are validated, sorted and de-duplicated and have no interval.
    """
    if not math.isfinite(duration) or duration <= 0:
        raise PerceptionError("media duration is unknown or zero; cannot plan frames")
    if explicit:
        times = sorted({round(float(t), 3) for t in explicit})
        if times[0] < 0 or times[-1] >= duration:
            raise PerceptionError(f"--at times must be inside 0 and {duration:.2f} s")
        if len(times) > max_frames:
            raise PerceptionError(f"--at lists {len(times)} times; the limit is {max_frames}")
        return times, None
    last = duration if end is None else min(end, duration)
    if not 0 <= start < last:
        raise PerceptionError("start must be at least 0 and before the end of the range")
    if every <= 0 or not math.isfinite(every):
        raise PerceptionError("every must be a positive number of seconds")
    span = last - start
    step = max(every, span / max_frames)
    count = max(1, math.ceil(span / step - 1e-9))
    step = span / count
    times = [round(min(start + (i + 0.5) * step, last - 0.001), 3) for i in range(count)]
    return times, round(step, 3)


def _grid_box(index: int, cols: int, width: int, height: int, margin: int = 2, padding: int = 2) -> dict[str, int]:
    row, col = divmod(index, cols)
    return {"row": row, "col": col, "x": margin + col * (width + padding),
            "y": margin + row * (height + padding), "width": width, "height": height}


def extract_frames(source: Path, times: list[float], work: Path, *, width: int,
                   font: str | None, timeout: float) -> None:
    """Write ``f_0000.jpg``... into ``work``; each frame carries a ``12.50s`` label if a font exists."""
    for index, t in enumerate(times):
        vf = f"scale={width}:-2"
        if font:
            size = max(12, width // 16)
            vf += (f",drawtext=fontfile={font}:text='{t:.2f}s':x=6:y=6:fontsize={size}:"
                   "fontcolor=white:box=1:boxcolor=black@0.65:boxborderw=4")
        run(["-ss", f"{t:.3f}", "-i", str(source), "-frames:v", "1", "-an", "-vf", vf,
             "-q:v", "3", str(work / f"f_{index:04d}.jpg")], timeout=timeout, what=f"frame at {t:.2f}s")


def make_sheets(source: Path, times: list[float], reasons: list[str], out_dir: Path, *, cols: int,
                rows: int, width: int, height: int, font: str | None, timeout: float) -> list[dict[str, Any]]:
    """Extract frames and tile them; return one record per sheet with per-cell time and box."""
    out_dir.mkdir(parents=True, exist_ok=True)
    per_sheet = cols * rows
    sheets: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="omniedit-frames-") as tmp:
        work = Path(tmp)
        extract_frames(source, times, work, width=width, font=font, timeout=timeout)
        for number, first in enumerate(range(0, len(times), per_sheet), 1):
            group = list(range(first, min(first + per_sheet, len(times))))
            folder = work / f"g{number}"
            folder.mkdir()
            for local, index in enumerate(group):
                shutil.copyfile(work / f"f_{index:04d}.jpg", folder / f"c_{local:04d}.jpg")
            used_rows = math.ceil(len(group) / cols)
            name = f"sheet_{number:03d}.jpg"
            run(["-framerate", "1", "-i", str(folder / "c_%04d.jpg"), "-vf",
                 f"tile={cols}x{used_rows}:padding=2:margin=2:color=black", "-frames:v", "1",
                 "-q:v", "3", str(out_dir / name)], timeout=timeout, what=f"contact sheet {number}")
            sheets.append({
                "file": f"sheets/{name}", "start_seconds": times[group[0]], "end_seconds": times[group[-1]],
                "columns": cols, "rows": used_rows,
                "cells": [{"index": local, "time_seconds": times[i], "reason": reasons[i],
                           **_grid_box(local, cols, width, height)} for local, i in enumerate(group)]})
    return sheets
