"""Cut-time alternatives around the outgoing shot's end, optionally snapped to the frame grid."""
from __future__ import annotations

MIN_KEEP = 0.25


def cut_timing_options(a: dict, b: dict | None = None, offsets=(-.5, -.25, 0, .25, .5), fps: float | None = None,
                       min_payoff: float = 0.25) -> list[dict]:
    """Earlier cuts trim the outgoing shot. Later cuts hold the outgoing shot into the incoming one,
    which needs handle on the outgoing clip and leaves the incoming shot shorter, so they are flagged."""
    start, end = float(a["start"]), float(a["end"])
    if start < 0 or end <= start:
        raise ValueError("shot must have a positive duration and non-negative start")
    limit = float(b["end"]) - max(min_payoff, 0.0) if b is not None else end
    results, seen = [], set()
    def add(offset: float) -> None:
        t = end + offset
        if fps:
            t = round(t * fps) / fps
        t = round(t, 4)
        ok = (start + MIN_KEEP <= t <= end) if offset <= 0 else (end < t <= limit)
        if offset == 0 or ok:
            if t not in seen:
                seen.add(t)
                results.append({"offset_seconds": round(t - end, 4), "cut_time": t, "needs_handle": t > end + 1e-9,
                                **({"frame": round(t * fps)} if fps else {})})
    for raw in offsets:
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise ValueError("offsets must be numeric")
        add(float(raw))
    add(0.0)
    return sorted(results, key=lambda r: r["cut_time"])
