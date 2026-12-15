"""Explainable smash-cut analysis over human-annotated shot metadata.

Exit codes: 0 success, 1 when --fail-on triggers, 2 for invalid input.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from omniedit_common.reporting import render_json

from .common_adapter import adapt_timeline
from .components import evaluate
from .diagnostics import diagnose, recommend, treatments
from .errors import InputError
from .profiles import COMPONENTS, DEFAULT_PROFILE, PROFILES, builtin, load_profile, validate_profile  # noqa: F401
from .report_engine import markdown_report, to_json  # noqa: F401
from .sequence import sequence_findings
from .timing import cut_timing_options
from .validation import frame_rate, validate  # noqa: F401

SCHEMA_VERSION = "2.0"
MIN_CONFIDENCE = 0.25
LIMITATIONS = [
    "Analysis uses supplied annotations and measurements; it does not inspect source video or audio.",
    "Scores are editorial heuristics, not probabilities of audience response or measures of artistic quality.",
    "Emotion distances use rough valence and arousal coordinates, and loudness is compared as supplied (use one measurement convention).",
    "Human review is required for motivation, comprehension, performance, accessibility, and final timing.",
]


def analyze_transition(a: dict, b: dict, profile: dict | None = None, fps: float | None = None) -> dict:
    p = validate_profile(profile)
    if a["duration"] <= 0 or b["duration"] <= 0:
        raise InputError("transition shots must have positive durations")
    parts, reasons, details = evaluate(a, b, p)
    weights = p["weights"]
    present = {k: v for k, v in parts.items() if v is not None and weights[k] > 0}
    wsum = sum(weights[k] for k in present)
    total = sum(weights.values())
    score = round(100 * sum(weights[k] * v for k, v in present.items()) / wsum, 2) if wsum else 0.0
    coverage = round(wsum / total, 3)
    confidence = round(coverage * min(a.get("annotation_confidence", 1.0), b.get("annotation_confidence", 1.0)), 3)
    threshold = p["smash_cut_threshold"]
    if confidence < MIN_CONFIDENCE:
        verdict = "insufficient_annotation"
    elif score >= threshold:
        verdict = "strong_candidate"
    elif score >= threshold * p["moderate_ratio"]:
        verdict = "moderate_candidate"
    else:
        verdict = "weak_candidate"
    pause = b.get("pause_before")
    dominant = max(present, key=lambda k: (present[k] * weights[k], k)) if present else None
    t = {"from_shot": a["id"], "to_shot": b["id"], "cut_time": round(a["end"], 3), "gap_before_seconds": round(b.get("gap_before", 0.0), 3),
         "score": score, "confidence": confidence, "coverage": coverage, "verdict": verdict,
         "components": {k: (None if v is None else round(v, 3)) for k, v in parts.items()},
         "dominant_component": dominant, "reasons": reasons,
         "contrast_fields": {"tonal": details["tonal"].get("fields", []), "visual": details["visual"].get("fields", [])},
         "audio_loudness_delta_db": details["audio"].get("loudness_delta_db"),
         "pause_before_seconds": round(pause, 3) if pause is not None else None}
    t["timing_options"] = cut_timing_options(a, b, p["timing_offsets"], fps, p["min_payoff_seconds"])
    t["diagnostics"] = diagnose(t, a, b, p)
    t["treatments"] = treatments(t, a, b, p)
    t["recommendation"] = recommend(t, p)
    return t


def analyze(data: Any, profile: dict | None = None) -> dict:
    data = adapt_timeline(data)
    shots = validate(data)
    fps = frame_rate(data)
    p = validate_profile(profile)
    ts = [analyze_transition(a, b, p, fps) for a, b in zip(shots, shots[1:])]
    count = lambda v: sum(t["verdict"] == v for t in ts)  # noqa: E731
    total = shots[-1]["end"] - shots[0]["start"]
    strong = count("strong_candidate")
    ranked = sorted((t for t in ts if t["verdict"] != "insufficient_annotation"), key=lambda t: (-t["score"], t["cut_time"]))
    summary = {"strong_candidates": strong, "moderate_candidates": count("moderate_candidate"),
               "weak_candidates": count("weak_candidate"), "insufficient_annotation": count("insufficient_annotation"),
               "mean_score": round(sum(t["score"] for t in ts) / len(ts), 2),
               "mean_confidence": round(sum(t["confidence"] for t in ts) / len(ts), 3),
               "strong_per_minute": round(strong / (total / 60), 2) if total > 0 else 0.0}
    return {"schema_version": SCHEMA_VERSION, "project": data.get("project", "Untitled"), "profile": p.get("name", "custom" if profile else "balanced"),
            "shot_count": len(shots), "transition_count": len(ts), "frame_rate": fps, "summary": summary,
            "ranking": [{"from_shot": t["from_shot"], "to_shot": t["to_shot"], "cut_time": t["cut_time"], "score": t["score"]} for t in ranked[:10]],
            "transitions": ts, "findings": sequence_findings(ts, shots, p), "limitations": LIMITATIONS}


def _worst(report: dict) -> set[str]:
    sev = {f["severity"] for f in report["findings"]}
    for t in report["transitions"]:
        sev |= {d["severity"] for d in t["diagnostics"]}
    return sev


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("--profile", type=Path, help="Standalone profile JSON object")
    ap.add_argument("--profile-name", choices=tuple(sorted(PROFILES)), default="balanced")
    ap.add_argument("--profiles-config", type=Path, help="Alternative catalogue; built-in profiles are used by default")
    ap.add_argument("--format", choices=("json", "markdown"), default="json")
    ap.add_argument("--output", type=Path)
    ap.add_argument("--fail-on", choices=("none", "warning"), default="none", help="Exit 1 when any warning diagnostic or finding exists")
    args = ap.parse_args(argv)
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        if args.profile:
            p = validate_profile(json.loads(args.profile.read_text(encoding="utf-8")))
        elif args.profiles_config:
            p = load_profile(args.profiles_config, args.profile_name)
        else:
            p = builtin(args.profile_name)
        report = analyze(data, p)
        out = render_json(report) if args.format == "json" else markdown_report(report)
        if args.output:
            args.output.write_text(out, encoding="utf-8")
        else:
            print(out, end="")
    except (OSError, json.JSONDecodeError, InputError) as exc:
        ap.exit(2, f"error: {exc}\n")
    return 1 if args.fail_on == "warning" and "warning" in _worst(report) else 0


if __name__ == "__main__":
    raise SystemExit(main())
