"""Plan inserts: windows -> candidates -> greedy timeline-order selection -> findings."""
from __future__ import annotations

from typing import Any

from .duplicates import find_duplicates
from .errors import EditorialError
from .profiles import apply_settings, load_profiles, validate_profile
from .relevance import relevance
from .rules import (SUGGESTED_SHOT, continuity, hold_fit, integrity, provenance, purpose_fit, technical)
from .scoring import combine, grade
from .treatments import defect_treatment, describe
from .validation import validate_project
from .variety import variety
from .windows import plan_windows

SCHEMA_VERSION = "2.0"


def _evaluate(asset: dict, segment: dict, window: dict, chosen: list[dict], profile: dict,
              synonyms: list[set[str]], rel_cache: dict) -> dict:
    gate = integrity(segment, asset)
    base = {"asset_id": asset["asset_id"], "window_id": window["window_id"], "segment_id": segment["segment_id"]}
    if gate["blocked"]:
        return {**base, "blocked": gate["blocked"]}
    key = (asset["asset_id"], segment["segment_id"])
    if key not in rel_cache:
        rel_cache[key] = relevance(segment, asset, synonyms)
    rel, rel_detail = rel_cache[key]
    pf, pf_notes = purpose_fit(segment, asset)
    cont, cont_notes, cont_treat = continuity(segment, asset)
    var, var_notes, reuse_conflict = variety(asset, window, chosen, profile)
    components = {"relevance": rel, "purpose_fit": pf, "continuity": cont, "provenance": provenance(asset),
                  "variety": var, "hold_fit": hold_fit(window["length"], asset), "technical": technical(asset)}
    result = combine(components, profile)
    if reuse_conflict:
        result["critical"] = list(dict.fromkeys([*result["critical"], "variety"]))
        result["score"] = min(result["score"], profile["minimum_score"] - 1)
    hold = round(min(window["length"], asset["usable_duration"]), 3)
    end = round(window["start"] + hold, 3)
    covered = all(window["start"] <= p <= end for p in window["edit_points"])
    notes = pf_notes + cont_notes + var_notes + gate["warnings"]
    treatments = list(gate["treatments"]) + [t for t in cont_treat if t not in gate["treatments"]]
    notes += [f"defect: {d}" for d in asset["defects"] if d != "watermark"]
    if hold < window["length"] - 1e-9:
        notes.append(f"clip has only {asset['usable_duration']:.2f}s usable; window shortened from {window['length']:.2f}s")
    if window["edit_points"] and not covered:
        notes.append("shortened clip no longer covers every edit point in this window")
    if result["critical"]:
        notes.append("critical component(s) below floor: " + ", ".join(result["critical"]))
    return {
        **base, "blocked": [], "shot_type": asset["shot_type"], "start": window["start"], "end": end, "hold": hold,
        "source_in": round(asset["usable_in"], 3), "source_out": round(asset["usable_in"] + hold, 3),
        "covers_edit_points": covered if window["edit_points"] else None,
        "score": result["score"], "confidence": result["confidence"], "critical": result["critical"],
        "grade": grade(result["score"], result["critical"], profile),
        "components": {k: (None if v is None else round(v, 4)) for k, v in components.items()},
        "relevance_detail": rel_detail,
        "treatments": treatments, "treatment_notes": [describe(t) for t in treatments]
        + [defect_treatment(d) for d in asset["defects"] if d != "watermark"],
        "warnings": list(dict.fromkeys(notes)),
    }


def _public(insert: dict) -> dict:
    return {k: v for k, v in insert.items() if k not in ("blocked",)}


def _finding(code: str, severity: str, message: str, **extra: Any) -> dict:
    return {"code": code, "severity": severity, "message": message, **extra}


def analyze_project(payload: Any, profiles: dict[str, dict] | None = None) -> dict:
    project = validate_project(payload)
    catalogue = profiles if profiles is not None else load_profiles()
    name = project["profile"]
    if name not in catalogue:
        raise EditorialError(f"unsupported profile: {name} (available: {', '.join(sorted(catalogue))})")
    profile = validate_profile({k: v for k, v in catalogue[name].items() if k != "name"}, name)
    if project["settings"]:
        profile = apply_settings(profile, project["settings"])
    segments, assets, synonyms = project["segments"], project["assets"], project["synonyms"]

    findings: list[dict] = []
    chosen: list[dict] = []
    window_reports: dict[str, list[dict]] = {}
    rel_cache: dict = {}
    blocked_log: list[dict] = []
    for seg in segments:
        windows, wf = plan_windows(seg, profile)
        findings += wf
        reports = []
        for window in windows:
            evals = [_evaluate(a, seg, window, chosen, profile, synonyms, rel_cache) for a in assets]
            blocked = [{"asset_id": e["asset_id"], "reasons": e["blocked"]} for e in evals if e["blocked"]]
            open_ = [e for e in evals if not e["blocked"]]
            eligible = sorted((e for e in open_ if e["grade"] != "weak"), key=lambda e: (-e["score"], e["asset_id"]))
            rejected = sorted((e for e in open_ if e["grade"] == "weak"), key=lambda e: (-e["score"], e["asset_id"]))[:3]
            selected = eligible[0] if eligible else None
            if selected:
                chosen.append(selected)
            blocked_log += [{"segment_id": seg["segment_id"], "window_id": window["window_id"], **b} for b in blocked]
            gap = None
            if not selected:
                need = seg["need_type"]
                gap = {"reason": "all candidates were blocked by the integrity gate" if blocked and not open_
                       else "no candidate reached the minimum score without a critical failure",
                       "suggested_shot": SUGGESTED_SHOT[need],
                       "topic": seg["topic"] or seg["visual_need"] or "(none given)"}
                findings.append(_finding(
                    "cutaway_required_uncovered" if window["required"] else "coverage_gap",
                    "error" if window["required"] or (blocked and not open_) else "warning",
                    f"{window['window_id']} ({window['start']:.1f}-{window['end']:.1f}s) has no usable insert; need {gap['suggested_shot']}",
                    segment_id=seg["segment_id"], window_id=window["window_id"]))
            reports.append({**window, "selected": _public(selected) if selected else None,
                            "alternatives": [_public(e) for e in eligible[1:profile["max_candidates"]]],
                            "rejected": [_public({k: e[k] for k in ("asset_id", "score", "grade", "critical", "warnings")}) for e in rejected],
                            "blocked": blocked, "gap": gap})
        window_reports[seg["segment_id"]] = reports

    timeline = sorted((w["selected"] for rs in window_reports.values() for w in rs if w["selected"]),
                      key=lambda i: (i["start"], i["asset_id"]))
    _program_findings(findings, segments, window_reports, timeline, profile, project, assets)
    seg_out = []
    for seg in segments:
        rs = window_reports[seg["segment_id"]]
        sel = [w["selected"] for w in rs if w["selected"]]
        if not rs:
            status = "protected" if seg["protected"] else "no_inserts_planned"
        elif not sel:
            status = "blocked_only" if all(w["blocked"] and not w["rejected"] for w in rs) and any(w["blocked"] for w in rs) else "uncovered"
        elif len(sel) < len(rs):
            status = "partial"
        else:
            status = "covered" if min(s["score"] for s in sel) >= profile["coverage_threshold"] else "thin"
        seg_out.append({"segment_id": seg["segment_id"], "start": seg["start"], "end": seg["end"],
                        "need_type": seg["need_type"], "status": status,
                        "cover_ratio": round(sum(s["hold"] for s in sel) / (seg["end"] - seg["start"]), 3),
                        "windows": rs})
    all_windows = [w for s in seg_out for w in s["windows"]]
    used = {i["asset_id"] for i in timeline}
    statuses: dict[str, int] = {}
    for s in seg_out:
        statuses[s["status"]] = statuses.get(s["status"], 0) + 1
    return {
        "schema_version": SCHEMA_VERSION,
        "project": {"title": project["title"], "profile": name, "target_duration_seconds": project["target_duration_seconds"]},
        "summary": {
            "a_roll_segments": len(segments), "b_roll_assets": len(assets), "windows": len(all_windows),
            "windows_filled": sum(1 for w in all_windows if w["selected"]), "inserts": len(timeline),
            "window_coverage": round(sum(1 for w in all_windows if w["selected"]) / len(all_windows), 3) if all_windows else None,
            "mean_confidence": round(sum(i["confidence"] for i in timeline) / len(timeline), 3) if timeline else None,
            "segment_status": statuses, "errors": sum(1 for f in findings if f["severity"] == "error"),
            "warnings": sum(1 for f in findings if f["severity"] == "warning"),
        },
        "segments": seg_out, "timeline": timeline, "findings": findings, "blocked": blocked_log,
        "duplicates": find_duplicates(assets),
        "unused_assets": [a["asset_id"] for a in assets if a["asset_id"] not in used],
        "methodology": {
            "weights": profile["weights"], "minimum_score": profile["minimum_score"], "strong_score": profile["strong_score"],
            "coverage_threshold": profile["coverage_threshold"], "critical": profile["critical"], "critical_floor": profile["critical_floor"],
            "metadata_only": True, "selection": "greedy in timeline order; variety depends on earlier picks",
            "limitations": [
                "Only supplied metadata is read; no video, audio or frames are analysed.",
                "Relevance is lexical (stemmed words and optional synonyms), not semantic or visual.",
                "verified_context, footage_kind and rights are user-supplied assertions, not independent checks.",
                "Scores and thresholds are uncalibrated working defaults; use them to rank review, not to decide.",
                "Placements are timeline seconds on the A-roll, to be confirmed in the NLE.",
            ]},
    }


def _program_findings(findings, segments, window_reports, timeline, profile, project, assets) -> None:
    for ins in timeline:
        if ins["score"] < profile["coverage_threshold"]:
            findings.append(_finding("thin_coverage", "warning",
                                     f"{ins['asset_id']} on {ins['window_id']} scores {ins['score']:.0f}, below the coverage threshold {profile['coverage_threshold']:.0f}",
                                     segment_id=ins["segment_id"], window_id=ins["window_id"], asset_id=ins["asset_id"]))
        if ins["confidence"] < 0.6:
            findings.append(_finding("low_confidence", "info",
                                     f"{ins['asset_id']} on {ins['window_id']}: only {ins['confidence']:.0%} of the score weight had data",
                                     segment_id=ins["segment_id"], window_id=ins["window_id"], asset_id=ins["asset_id"]))
        for w in ins["warnings"]:
            if "rights status" in w or "not verified" in w or "could be read as the real event" in w or "unknown for a specific-event" in w:
                findings.append(_finding("integrity_warning", "warning", f"{ins['asset_id']}: {w}",
                                         segment_id=ins["segment_id"], window_id=ins["window_id"], asset_id=ins["asset_id"]))
        if ins["covers_edit_points"] is False:
            findings.append(_finding("edit_point_uncovered", "error",
                                     f"{ins['asset_id']} on {ins['window_id']} is too short to cover every edit point",
                                     segment_id=ins["segment_id"], window_id=ins["window_id"], asset_id=ins["asset_id"]))
        if any("already used" in w for w in ins["warnings"]):
            findings.append(_finding("asset_reused", "warning", f"{ins['asset_id']} reused soon after an earlier use",
                                     asset_id=ins["asset_id"], window_id=ins["window_id"]))
    run = 1
    for prev, cur in zip(timeline, timeline[1:]):
        run = run + 1 if prev["shot_type"] and prev["shot_type"] == cur["shot_type"] else 1
        if run == 3:
            findings.append(_finding("shot_type_run", "info", f"three '{cur['shot_type']}' inserts in a row ending at {cur['window_id']}",
                                     window_id=cur["window_id"]))
        gap = cur["start"] - prev["end"]
        if 0 <= gap < profile["min_insert_gap"] and prev["segment_id"] != cur["segment_id"]:
            findings.append(_finding("short_gap_between_inserts", "info",
                                     f"only {gap:.2f}s of A-roll between {prev['window_id']} and {cur['window_id']}",
                                     window_id=cur["window_id"]))
    for seg in segments:
        if seg["protected"]:
            continue
        cursor = seg["start"]
        longest = 0.0
        for w in sorted((w["selected"] for w in window_reports[seg["segment_id"]] if w["selected"]), key=lambda s: s["start"]):
            longest = max(longest, w["start"] - cursor)
            cursor = w["end"]
        longest = max(longest, seg["end"] - cursor)
        if longest > profile["max_uncovered_seconds"] + 1e-9:
            findings.append(_finding("long_talking_head", "warning",
                                     f"{seg['segment_id']} has {longest:.1f}s on A-roll without an insert (profile limit {profile['max_uncovered_seconds']:.0f}s)",
                                     segment_id=seg["segment_id"]))
    target = project["target_duration_seconds"]
    if target and segments and segments[-1]["end"] > target + 0.5:
        findings.append(_finding("over_target_duration", "warning",
                                 f"A-roll runs to {segments[-1]['end']:.1f}s, past the {target:.1f}s target"))
    used = {i["asset_id"] for i in timeline}
    for a in assets:
        if a["asset_id"] not in used:
            findings.append(_finding("unused_asset", "info", f"{a['asset_id']} is not used in any recommended insert", asset_id=a["asset_id"]))
        if a["usable_duration"] < profile["hold_min"]:
            findings.append(_finding("asset_shorter_than_min_hold", "info",
                                     f"{a['asset_id']} has {a['usable_duration']:.2f}s usable, below the profile minimum hold {profile['hold_min']:.1f}s",
                                     asset_id=a["asset_id"]))
    for dup in find_duplicates(assets):
        findings.append(_finding("duplicate_assets", "warning", f"possible duplicates ({dup['kind']}): " + ", ".join(dup["asset_ids"]) + f" — {dup['basis']}"))
