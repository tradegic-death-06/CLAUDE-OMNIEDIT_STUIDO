"""Scene-level checks across all cuts: axis history, establishing shots, instability."""
from __future__ import annotations

from typing import Any

ESTABLISHING = ("extreme_wide", "wide", "medium_wide")


def analyze(shots: list[dict[str, Any]], transitions: list[dict[str, Any]],
            profile: dict[str, Any]) -> dict[str, Any]:
    """Summarise each scene and flag patterns no single cut shows."""
    s = profile["sequence"]
    findings: list[dict[str, Any]] = []
    scenes: dict[str, dict[str, Any]] = {}
    for shot in shots:
        info = scenes.setdefault(shot["scene_id"], {"scene_id": shot["scene_id"], "shot_count": 0,
                                                    "first_shot": shot["id"], "cuts": 0,
                                                    "needs_attention": 0, "axis_flips": 0})
        info["shot_count"] += 1
        info.setdefault("first_size", shot.get("shot_size"))
    for t in transitions:
        if t["verdict"] == "scene_change":
            continue
        scene = scenes[next(x["scene_id"] for x in shots if x["id"] == t["from_shot"])]
        scene["cuts"] += 1
        if t["verdict"] in ("needs_treatment", "reject"):
            scene["needs_attention"] += 1
        if (t["adjusted_components"].get("axis") or 0.0) >= profile["thresholds"]["component_treat_at"]:
            scene["axis_flips"] += 1
    for info in scenes.values():
        if info["shot_count"] >= s["min_shots_for_establishing"] and info["first_size"] is not None \
                and info["first_size"] not in ESTABLISHING:
            findings.append({
                "code": "no_establishing_shot", "severity": "info", "scene_id": info["scene_id"],
                "message": f"Scene {info['scene_id']} opens on a {info['first_size']} shot; viewers have no "
                           "wide shot to learn the room and where each character sits."})
        if info["axis_flips"] > s["max_unresolved_axis_flips"]:
            findings.append({
                "code": "repeated_axis_crossing", "severity": "warning", "scene_id": info["scene_id"],
                "message": f"Scene {info['scene_id']} crosses the 180 degree line {info['axis_flips']} times "
                           f"without cover (limit {s['max_unresolved_axis_flips']}); the geography becomes unreadable."})
        if info["cuts"] >= 3 and info["needs_attention"] / info["cuts"] > s["unstable_cut_share"]:
            findings.append({
                "code": "scene_continuity_unstable", "severity": "warning", "scene_id": info["scene_id"],
                "message": f"{info['needs_attention']} of {info['cuts']} cuts in scene {info['scene_id']} need "
                           f"treatment (limit {s['unstable_cut_share']:.0%}); consider reselecting coverage for the whole scene."})
    return {"scene_count": len(scenes), "scenes": list(scenes.values()), "findings": findings}
