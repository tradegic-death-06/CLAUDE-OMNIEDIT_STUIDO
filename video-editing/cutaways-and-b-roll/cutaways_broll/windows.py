"""Plan where inserts can go inside each A-roll segment."""
from __future__ import annotations

# Hold multipliers per need. Heuristic: establishing and mood shots earn longer holds, details shorter.
NEED_HOLD = {"establish_context": 1.35, "show_process": 1.15, "show_detail": 0.8, "cover_edit": 0.8,
             "illustrate_concept": 1.0, "show_subject": 1.0, "support_mood": 1.25, "unspecified": 1.0}
MIN_WINDOW = 0.8


def target_hold(need_type: str, profile: dict) -> float:
    mid = profile["hold_min"] + 0.5 * (profile["hold_max"] - profile["hold_min"])
    return round(max(profile["hold_min"], min(profile["hold_max"], mid * NEED_HOLD.get(need_type, 1.0))), 3)


def _extend(start: float, end: float, want: float, lo: float, hi: float) -> tuple[float, float]:
    end = min(hi, start + want) if end - start < want else end
    if end - start < want:
        start = max(lo, end - want)
    return start, end


def plan_windows(segment: dict, profile: dict) -> tuple[list[dict], list[dict]]:
    """Return (windows, findings). Windows are sorted, non-overlapping and inside the segment."""
    findings: list[dict] = []
    sid, lo, hi = segment["segment_id"], segment["start"], segment["end"]
    length = hi - lo
    if segment["protected"]:
        findings.append({"code": "protected_segment", "severity": "info", "segment_id": sid,
                         "message": "segment is protected (stay on the A-roll); no inserts planned"})
        return [], findings
    has_need = segment["need_type"] != "unspecified" or segment["topic"] or segment["visual_need"] or segment["subjects"]
    if not has_need and not segment["edit_points"]:
        findings.append({"code": "no_visual_need", "severity": "info", "segment_id": sid,
                         "message": "no topic, visual need, subject or edit point declared; nothing to plan"})
        return [], findings
    if length < MIN_WINDOW:
        findings.append({"code": "segment_too_short", "severity": "warning", "segment_id": sid,
                         "message": f"segment is {length:.2f}s; shorter than the {MIN_WINDOW}s minimum insert"})
        return [], findings
    hold = min(target_hold(segment["need_type"], profile), length)
    raw: list[tuple[float, float, list[float], bool]] = []
    pts = segment["edit_points"]
    i = 0
    while i < len(pts):
        j = i
        while j + 1 < len(pts) and (pts[j + 1] + profile["edit_tail"]) - (pts[i] - profile["edit_lead"]) <= profile["hold_max"]:
            j += 1
        s = max(lo, pts[i] - profile["edit_lead"])
        e = min(hi, pts[j] + profile["edit_tail"])
        s, e = _extend(s, e, hold, lo, hi)
        raw.append((s, e, pts[i:j + 1], True))
        i = j + 1
    if not pts:
        count = max(1, round(length / profile["max_uncovered_seconds"]))
        for k in range(count):
            if segment["need_type"] == "establish_context" and count == 1:
                s = lo
            else:
                centre = lo + length * (0.45 if count == 1 else (k + 0.5) / count)
                s = centre - hold / 2
            s = max(lo, min(hi - hold, s))
            raw.append((s, min(hi, s + hold), [], False))
    merged: list[tuple[float, float, list[float], bool]] = []
    for s, e, p, req in sorted(raw):
        if merged and s < merged[-1][1] + profile["min_insert_gap"]:
            ps, pe, pp, pr = merged[-1]
            merged[-1] = (ps, max(pe, e), pp + p, pr or req)
        else:
            merged.append((s, e, p, req))
    windows = [{"window_id": f"{sid}-W{n}", "segment_id": sid, "start": round(s, 3), "end": round(e, 3),
                "length": round(e - s, 3), "edit_points": p, "required": req}
               for n, (s, e, p, req) in enumerate(merged, 1)]
    # cover-ratio trim: drop optional windows from the end until under the cap
    while windows and sum(w["length"] for w in windows) / length > profile["max_cover_ratio"] + 1e-9:
        optional = [w for w in windows if not w["required"]]
        if not optional:
            findings.append({"code": "over_cover", "severity": "warning", "segment_id": sid,
                             "message": f"required windows cover {sum(w['length'] for w in windows) / length:.0%} of the segment "
                                        f"(profile limit {profile['max_cover_ratio']:.0%}); consider trimming cutaways"})
            break
        windows.remove(optional[-1])
    return windows, findings
