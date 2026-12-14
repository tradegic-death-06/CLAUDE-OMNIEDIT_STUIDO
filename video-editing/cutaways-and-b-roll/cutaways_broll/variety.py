"""Variety component, evaluated in timeline order against the inserts already chosen."""
from __future__ import annotations


def variety(asset: dict, window: dict, chosen: list[dict], profile: dict) -> tuple[float, list[str], bool]:
    """Return (score, notes, reuse_conflict). Reusing a clip inside the reuse gap is a conflict, not just a lower score."""
    notes: list[str] = []
    score = 1.0
    conflict = False
    prior_uses = [c for c in chosen if c["asset_id"] == asset["asset_id"]]
    if prior_uses:
        gap = window["start"] - max(c["end"] for c in prior_uses)
        if gap < profile["reuse_gap_seconds"]:
            score = 0.0
            conflict = True
            notes.append(f"asset already used {gap:.1f}s earlier (profile reuse gap {profile['reuse_gap_seconds']:.0f}s)")
        else:
            score = min(score, 0.5)
            notes.append("asset is reused later in the cut")
    shot = asset["shot_type"]
    if shot:
        run = 0
        for c in reversed(chosen):
            if c["shot_type"] == shot:
                run += 1
            else:
                break
        if run >= 2:
            score = min(score, 0.2)
            notes.append(f"third '{shot}' insert in a row")
        elif run == 1:
            score = min(score, 0.6)
            notes.append(f"same shot type ('{shot}') as the previous insert")
    return round(score, 4), notes, conflict
