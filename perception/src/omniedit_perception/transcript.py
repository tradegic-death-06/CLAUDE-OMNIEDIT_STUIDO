"""Read SRT or WebVTT subtitles so spoken words can sit on the same timeline as the pictures."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .errors import PerceptionError

MAX_BYTES = 5_000_000
MAX_CUES = 20000
_CUE = re.compile(r"((?:\d+:)?\d{1,2}:\d{2}[.,]\d{1,3})\s*-->\s*((?:\d+:)?\d{1,2}:\d{2}[.,]\d{1,3})")
_TAG = re.compile(r"<[^>]+>|\{\\[^}]*\}")


def _seconds(stamp: str) -> float:
    parts = stamp.replace(",", ".").split(":")
    total = 0.0
    for part in parts:
        total = total * 60 + float(part)
    return round(total, 3)


def read_cues(path: str | Path) -> list[dict[str, Any]]:
    """Parse ``path`` into ``[{start_seconds, end_seconds, text}]`` sorted by start."""
    source = Path(path)
    if not source.is_file():
        raise PerceptionError(f"Transcript file does not exist: {source}")
    if source.stat().st_size > MAX_BYTES:
        raise PerceptionError(f"Transcript is larger than {MAX_BYTES} bytes")
    try:
        text = source.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise PerceptionError(f"Cannot read transcript as UTF-8 text: {exc}") from exc
    cues = []
    for block in re.split(r"\r?\n\s*\r?\n", text):
        lines = [ln for ln in block.splitlines() if ln.strip()]
        for i, line in enumerate(lines):
            match = _CUE.search(line)
            if not match:
                continue
            start, end = _seconds(match.group(1)), _seconds(match.group(2))
            body = " ".join(_TAG.sub("", ln).strip() for ln in lines[i + 1:]).strip()
            if end > start and body:
                cues.append({"start_seconds": start, "end_seconds": end, "text": body})
            break
    if not cues:
        raise PerceptionError("No subtitle cues found; expected SRT or WebVTT text")
    if len(cues) > MAX_CUES:
        raise PerceptionError(f"Transcript has more than {MAX_CUES} cues")
    return sorted(cues, key=lambda c: c["start_seconds"])


def cues_for_sheet(cues: list[dict[str, Any]], start: float, end: float) -> list[dict[str, Any]]:
    """Cues that overlap the window ``start``..``end``."""
    return [c for c in cues if c["start_seconds"] <= end and c["end_seconds"] >= start]
