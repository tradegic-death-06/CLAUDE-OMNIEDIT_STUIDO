"""Programme-level checks across all cuts: speaker timing, angle balance, ping-pong, drift."""
from __future__ import annotations

from typing import Any

from . import rules

WIDE_RESET_SIZES = ("extreme_wide", "wide", "medium_wide")


def _finding(code: str, severity: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"code": code, "severity": severity, "message": message, **extra}


def speaker_events(segments: list[dict[str, Any]], angles: dict[str, Any],
                   speech: list[dict[str, Any]] | None, profile: dict[str, Any]) -> list[dict[str, Any]]:
    """How long the programme took to show each new speaker after they started talking."""
    if not speech:
        return []
    events: list[dict[str, Any]] = []
    previous = None
    for item in speech:
        who = item["speaker_id"]
        if item["end"] - item["start"] < profile["speaker"]["min_speech_s"]:
            continue  # a short interjection does not take the floor
        if who != previous:
            shown_at = None
            for seg in segments:
                if seg["end"] <= item["start"] or seg["start"] >= item["end"]:
                    continue
                if who in angles[seg["angle"]]["subjects"]:
                    shown_at = max(seg["start"], item["start"])
                    break
            events.append({"time": round(item["start"], 3), "speaker": who,
                           "shown": shown_at is not None,
                           "lag_s": None if shown_at is None else round(shown_at - item["start"], 3)})
        previous = who
    return events


def _ping_pong(segments: list[dict[str, Any]], profile: dict[str, Any]) -> list[tuple[int, int]]:
    """Runs of segments alternating between two angles, each shorter than the ping-pong hold."""
    p = profile["program"]
    runs: list[tuple[int, int]] = []
    i = 0
    while i < len(segments) - 1:
        a, b = segments[i]["angle"], segments[i + 1]["angle"]
        j = i
        if a != b:
            while j < len(segments) and segments[j]["duration"] < p["ping_pong_hold_s"] \
                    and segments[j]["angle"] == (a if (j - i) % 2 == 0 else b):
                j += 1
        if j - i - 1 >= p["ping_pong_min_cuts"]:
            runs.append((i, j - 1))
            i = j
        else:
            i += 1
    return runs


def analyze(segments: list[dict[str, Any]], transitions: list[dict[str, Any]], angles: dict[str, Any],
            speech: list[dict[str, Any]] | None, profile: dict[str, Any], fps: float) -> dict[str, Any]:
    """Summarise the programme and flag patterns no single cut shows."""
    p = profile["program"]
    findings: list[dict[str, Any]] = []
    total = sum(s["duration"] for s in segments)
    usage = {aid: {"seconds": 0.0, "segments": 0} for aid in angles}
    for seg in segments:
        usage[seg["angle"]]["seconds"] += seg["duration"]
        usage[seg["angle"]]["segments"] += 1
    for aid, info in usage.items():
        info["seconds"] = round(info["seconds"], 3)
        info["share"] = round(info["seconds"] / total, 3) if total else 0.0
        if info["segments"] == 0:
            findings.append(_finding("unused_angle", "info", f"Angle {aid} is never used in the programme.",
                                     angle=aid))
        elif info["share"] > p["max_angle_share"] and len(segments) >= 4:
            findings.append(_finding(
                "angle_overuse", "info",
                f"Angle {aid} fills {info['share']:.0%} of the programme (limit {p['max_angle_share']:.0%}); "
                "the other cameras add little.", angle=aid))
    first = segments[0]
    value, measured = rules.availability(first, angles[first["angle"]], profile, fps)
    if value is not None and value > 0.0 and measured["uncovered_s"] > 0.5 / fps:
        findings.append(_finding(
            "first_segment_unavailable", "warning",
            f"The opening segment {first['id']} uses {first['angle']} for {measured['uncovered_s']} s "
            "outside its available footage.", segment=first["id"]))
    for seg in segments:
        if seg["duration"] > profile["hold"]["max_hold_s"]:
            findings.append(_finding(
                "long_hold", "info",
                f"Segment {seg['id']} holds {seg['duration']:.1f} s on {seg['angle']} "
                f"(limit {profile['hold']['max_hold_s']} s); consider a cut or a push-in.", segment=seg["id"]))
    for lo, hi in _ping_pong(segments, profile):
        findings.append(_finding(
            "ping_pong", "warning",
            f"Segments {segments[lo]['id']} to {segments[hi]['id']} alternate between two angles "
            f"{hi - lo} times with holds under {p['ping_pong_hold_s']} s; the cutting reads as a tic.",
            first=segments[lo]["id"], last=segments[hi]["id"]))
    events = speaker_events(segments, angles, speech, profile)
    for event in events:
        if not event["shown"]:
            findings.append(_finding(
                "speaker_never_shown", "warning",
                f"{event['speaker']} starts speaking at {event['time']} s and is never on screen during that turn.",
                time=event["time"], speaker=event["speaker"]))
        elif event["lag_s"] > profile["speaker"]["lag_tolerance_s"]:
            findings.append(_finding(
                "speaker_change_late", "warning",
                f"The programme shows {event['speaker']} {event['lag_s']} s after they start speaking at "
                f"{event['time']} s (limit {profile['speaker']['lag_tolerance_s']} s).",
                time=event["time"], speaker=event["speaker"], lag_s=event["lag_s"]))
    sync = profile["sync"]
    for aid in usage:
        errors = [rules.sync_error_ms(angles[aid], s["start"], s["end"], profile)
                  for s in segments if s["angle"] == aid]
        worst = max((e for e in errors if e is not None), default=None)
        if worst is not None and worst > sync["tolerance_ms"]:
            findings.append(_finding(
                "sync_drift", "warning" if worst >= sync["saturation_ms"] else "info",
                f"Angle {aid} may be up to {worst:.0f} ms out of sync by its last use "
                f"(limit {sync['tolerance_ms']:.0f} ms); check it against the audio mid-programme.",
                angle=aid, error_ms=round(worst, 1)))
    if any("shot_size" in a for a in angles.values()):
        edges = [segments[0]["start"]] + [e for s in segments if angles[s["angle"]].get("shot_size") in WIDE_RESET_SIZES
                                          for e in (s["start"], s["end"])] + [segments[-1]["end"]]
        stretch = max((edges[i + 1] - edges[i] for i in range(0, len(edges) - 1, 2)), default=0.0)
        if stretch >= p["wide_reset_s"]:
            findings.append(_finding(
                "no_wide_reset", "info",
                f"{stretch:.0f} s pass without a wide shot (limit {p['wide_reset_s']:.0f} s); "
                "viewers lose the room."))
    scored = [t for t in transitions if t["verdict"] not in ("no_switch",)]
    needing = sum(1 for t in scored if t["verdict"] in ("needs_treatment", "reject"))
    if len(scored) >= 3 and needing / len(scored) > p["unstable_cut_share"]:
        findings.append(_finding(
            "programme_unstable", "warning",
            f"{needing} of {len(scored)} cuts need treatment (limit {p['unstable_cut_share']:.0%}); "
            "consider re-switching the programme."))
    return {"duration_s": round(total, 3), "angle_usage": usage, "speaker_events": events,
            "findings": findings}
