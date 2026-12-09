"""Sound-side measurements and repairs for a cut."""
from __future__ import annotations

import math
from typing import Any

from .util import clamp01

# Risk that a cut lands somewhere a listener hears it, by annotated edge state.
SPEECH_EDGE_RISK = {"pause": 0.05, "music": 0.20, "word_boundary": 0.25, "breath": 0.30,
                    "noise": 0.70, "mid_word": 1.00}


def _edge(segment: dict[str, Any], side: str) -> dict[str, Any]:
    return segment.get("audio", {}).get(side, {})


def edge_pair(a: dict[str, Any], b: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Outgoing tail and incoming head annotations."""
    return _edge(a, "tail"), _edge(b, "head")


def level_delta(tail: dict[str, Any], head: dict[str, Any]) -> float | None:
    """Absolute difference in edge level, dB."""
    if "level_db" in tail and "level_db" in head:
        return abs(head["level_db"] - tail["level_db"])
    return None


def tone_delta(tail: dict[str, Any], head: dict[str, Any]) -> float | None:
    """Absolute difference in background noise floor, dB."""
    if "room_tone_db" in tail and "room_tone_db" in head:
        return abs(head["room_tone_db"] - tail["room_tone_db"])
    return None


def edge_mismatch(tail: dict[str, Any], head: dict[str, Any], profile: dict[str, Any]) -> float | None:
    """0..1 audibility of the level or room-tone step at the cut, None when unmeasured."""
    a = profile["audio"]
    parts = []
    lvl, tone = level_delta(tail, head), tone_delta(tail, head)
    if lvl is not None:
        parts.append(clamp01((lvl - a["level_tolerance_db"])
                             / (a["level_saturation_db"] - a["level_tolerance_db"])))
    if tone is not None:
        parts.append(clamp01((tone - a["tone_tolerance_db"])
                             / (a["tone_saturation_db"] - a["tone_tolerance_db"])))
    if "noise" in (tail.get("state"), head.get("state")):
        parts.append(0.8)
    return max(parts) if parts else None


def speech_risk(tail: dict[str, Any], head: dict[str, Any]) -> float | None:
    """Worst annotated edge state of the two sides, 0..1."""
    values = [SPEECH_EDGE_RISK[e["state"]] for e in (tail, head) if "state" in e]
    return max(values) if values else None


def total_pause(tail: dict[str, Any], head: dict[str, Any]) -> float | None:
    """Silence left at the cut: tail silence plus head silence, seconds."""
    if "silence_s" in tail and "silence_s" in head:
        return tail["silence_s"] + head["silence_s"]
    return None


def pause_risk(total: float | None, profile: dict[str, Any], intent: str) -> float | None:
    """Risk that the remaining pause sounds clipped (too short) or untouched (too long)."""
    if total is None:
        return None
    p = profile["pause"]
    if total < p["min_s"]:
        return clamp01((p["min_s"] - total) / p["min_s"]) if p["min_s"] else 0.0
    if total > p["max_s"] and intent != "stylistic":
        return clamp01((total - p["max_s"]) / p["max_s"]) if p["max_s"] else 1.0
    return 0.0


def crossfade_plan(tail: dict[str, Any], head: dict[str, Any], fps: float,
                   profile: dict[str, Any]) -> dict[str, Any]:
    """Audio fade length for the cut: short when edges match, longer when the floor differs."""
    a = profile["audio"]
    lvl, tone = level_delta(tail, head), tone_delta(tail, head)
    mismatch = bool((tone is not None and tone > a["tone_tolerance_db"])
                    or (lvl is not None and lvl > a["level_tolerance_db"]))
    ms = a["mismatch_crossfade_ms"] if mismatch else a["crossfade_ms"]
    return {"duration_ms": ms, "min_frames": max(1, math.ceil(ms / 1000.0 * fps)),
            "reason": "edge level or room tone differs" if mismatch else "edges match; remove click only",
            "needs_handles": True}


def pause_plan(tail: dict[str, Any], head: dict[str, Any], total: float | None,
               profile: dict[str, Any]) -> dict[str, Any] | None:
    """Seconds to trim or add so the remaining pause lands on the profile target."""
    if total is None:
        return None
    p = profile["pause"]
    if total > p["max_s"]:
        trim = round(total - p["target_s"], 3)
        tail_share = round(trim * tail["silence_s"] / total, 3)
        return {"action": "trim", "seconds": trim,
                "from_tail_s": tail_share, "from_head_s": round(trim - tail_share, 3)}
    if total < p["min_s"]:
        return {"action": "add", "seconds": round(p["target_s"] - total, 3),
                "note": "keep source handle or extend with matching room tone"}
    return None
