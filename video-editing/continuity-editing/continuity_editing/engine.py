"""Continuity analysis: measure every cut, rank the risk, recommend fixes, check scenes."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import scoring, sequence, treatments
from .errors import InputError
from .profiles import default_profile, load_profile, validate_profile
from .validation import validate_input

SCHEMA_VERSION = "1.0"
MIN_CONFIDENCE = 0.25
DEFAULT_PROFILE_NAME = "dialogue_scene"
VERDICT_ORDER = ("scene_change", "clean", "acceptable", "insufficient_annotation",
                 "needs_treatment", "reject")
LIMITATIONS = (
    "The analysis works from supplied annotations and measurements; it does not read pixels or audio.",
    "Risk is a heuristic ranking of how likely a cut is to read as a continuity error, not a measured audience response.",
    "Axis side, screen direction and eyeline must be annotated from the delivered frame, after any flip already applied.",
    "A cut between two scenes is not scored; continuity inside each scene is.",
    "A recommended flip, grade shift or trim is a starting value; play the cut before accepting it.",
)
DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config" / "continuity-profiles.json"


def _diagnostic(code: str, severity: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": severity, "message": message}


def _scene_change(a: dict[str, Any], b: dict[str, Any], measures: dict[str, Any]) -> dict[str, Any]:
    diagnostics = [_diagnostic("scene_change", "info",
                               f"Scene changes from {a['scene_id']} to {b['scene_id']}; spatial continuity is not scored.")]
    if a.get("time_of_day") and b.get("time_of_day") and a["time_of_day"] != b["time_of_day"]:
        diagnostics.append(_diagnostic("time_changes_across_scenes", "info",
                                       "Time of day differs between scenes; confirm the story supports it."))
    return {"components": {k: None for k in scoring.COMPONENTS}, "risk": 0.0, "confidence": 1.0,
            "verdict": "scene_change", "reasons": [], "diagnostics": diagnostics, "treatments": []}


def analyze_transition(a: dict[str, Any], b: dict[str, Any], frame: dict[str, float],
                       intent: str, profile: dict[str, Any]) -> dict[str, Any]:
    """Analyse the cut from shot ``a`` into shot ``b``."""
    covers = list(b.get("covers", []))
    measures = scoring.measure_cut(a, b)
    base = {"from_shot": a["id"], "to_shot": b["id"], "cut_time": round(a["end"], 6),
            "scene_id": b["scene_id"], "covers": covers}
    tolerance = 0.5 / frame["fps"]
    if a["scene_id"] != b["scene_id"]:
        out = _scene_change(a, b, measures)
        raw = out.pop("components")
        return {**base, "measures": _round(measures), "components": raw, "adjusted_components": dict(raw), **out}
    raw = scoring.components(a, b, measures, profile)
    adjusted = scoring.apply_cover(raw, covers)
    score, coverage = scoring.risk(adjusted, profile, intent)
    confidence = round(coverage * min(a["annotation_confidence"], b["annotation_confidence"]), 3)
    diagnostics: list[dict[str, str]] = []
    reasons: list[str] = []
    t = profile["thresholds"]
    if measures["timeline_gap_s"] > tolerance:
        diagnostics.append(_diagnostic("not_adjacent", "warning",
                                       f"{measures['timeline_gap_s']:.3f} s of timeline separates the two shots; this is not a direct cut."))
    if raw["axis"] is None and "axis_side" not in a and "axis_side" not in b:
        diagnostics.append(_diagnostic("axis_unknown", "warning",
                                       "Neither shot declares axis_side; the 180 degree rule was not checked."))
    if b.get("reverse_shot") and raw["eyeline"] is None:
        diagnostics.append(_diagnostic("eyeline_unknown", "warning",
                                       "A reverse shot is declared but eyeline data is missing, so the look match was not scored."))
    if raw["screen_direction"] is None and a.get("screen_direction", {}).get("tail") \
            and b.get("screen_direction", {}).get("head"):
        diagnostics.append(_diagnostic("direction_not_comparable", "info",
                                       "The two shots name different subjects, so screen direction was not compared."))
    for cover in covers:
        if cover in ("neutral_shot", "camera_move") and raw["axis"] == 0.0 \
                and raw["screen_direction"] in (0.0, None):
            diagnostics.append(_diagnostic("cover_not_needed", "info",
                                           f"Cover {cover!r} is declared but the axis and direction already match."))
    hard = [k for k in ("axis", "screen_direction") if (adjusted[k] or 0.0) >= t["hard_fail_at"]]
    hard_fail = len(hard) == 2
    if hard_fail:
        score = max(score, float(t["reject_at"]))
        reasons.append("Hard failure: the camera crossed the line and screen direction reversed with no cover.")
    serious = [] if hard_fail else scoring.triggered(adjusted, profile, intent)
    if serious:
        score = max(score, float(t["treat_at"]))
        reasons.append("Serious on its own: " + ", ".join(f"{k} {adjusted[k]:.2f}" for k in serious) + ".")
    if hard_fail:
        verdict = "reject"
    elif confidence < MIN_CONFIDENCE:
        reasons.append(f"Only {confidence:.0%} of the evidence is annotated.")
        verdict = "insufficient_annotation"
    elif score >= t["reject_at"]:
        verdict = "reject"
    elif score >= t["treat_at"]:
        verdict = "needs_treatment"
    else:
        verdict = "clean" if score < t["clean_below"] else "acceptable"
    plan = [] if verdict in ("clean", "acceptable", "insufficient_annotation") \
        else treatments.build(a, b, profile, measures, adjusted, covers)
    return {**base, "measures": _round(measures),
            "components": {k: None if v is None else round(v, 3) for k, v in raw.items()},
            "adjusted_components": {k: None if v is None else round(v, 3) for k, v in adjusted.items()},
            "risk": round(score, 1), "confidence": confidence, "verdict": verdict,
            "reasons": reasons, "diagnostics": diagnostics, "treatments": plan}


def _round(value: Any) -> Any:
    if isinstance(value, float):
        return round(value, 4)
    if isinstance(value, dict):
        return {k: _round(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_round(v) for v in value]
    return value


def analyze(data: Any, profile: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate ``data`` and return the full report."""
    prof = validate_profile(profile)
    request = validate_input(data)
    shots, frame, intent = request["shots"], request["frame"], request["intent"]
    transitions = [analyze_transition(shots[i], shots[i + 1], frame, intent, prof)
                   for i in range(len(shots) - 1)]
    scenes = sequence.analyze(shots, transitions, prof)
    counts = {v: sum(1 for t in transitions if t["verdict"] == v) for v in VERDICT_ORDER}
    scored = [t for t in transitions if t["verdict"] != "scene_change"]
    worst = sorted(scored, key=lambda t: t["risk"], reverse=True)[:3]
    by_component: dict[str, int] = {}
    for t in scored:
        for key in scoring.COMPONENTS:
            if (t["adjusted_components"].get(key) or 0.0) >= prof["thresholds"]["component_treat_at"]:
                by_component[key] = by_component.get(key, 0) + 1
    warnings = ["No frame rate supplied; assumed 25 fps."] if request["frame_assumed"] else []
    if not scored:
        warnings.append("Every cut is a scene change, so no continuity was scored.")
    return {
        "schema_version": SCHEMA_VERSION, "project": request["project"], "intent": intent,
        "profile": prof["name"], "frame": frame, "shot_count": len(shots),
        "transition_count": len(transitions),
        "summary": {
            "verdict_counts": {k: v for k, v in counts.items() if v},
            "scored_cuts": len(scored),
            "mean_risk": round(sum(t["risk"] for t in scored) / len(scored), 1) if scored else 0.0,
            "components_at_fault": dict(sorted(by_component.items())),
            "highest_risk": [{"cut": f"{t['from_shot']}->{t['to_shot']}", "risk": t["risk"],
                              "verdict": t["verdict"]} for t in worst]},
        "scenes": scenes, "transitions": transitions,
        "warnings": warnings, "limitations": list(LIMITATIONS),
    }


def markdown_report(report: dict[str, Any]) -> str:
    """Render ``report`` as a Markdown review sheet."""
    s = report["summary"]
    lines = [f"# Continuity analysis: {report['project']}", "",
             f"Intent `{report['intent']}`, profile `{report['profile']}`, "
             f"{report['shot_count']} shots, {report['transition_count']} cuts, "
             f"{report['scenes']['scene_count']} scene(s).", "",
             f"- Mean risk (scored cuts): {s['mean_risk']}",
             "- Verdicts: " + ", ".join(f"{k} {v}" for k, v in s["verdict_counts"].items()),
             "- Components at fault: " + (", ".join(f"{k} {v}" for k, v in s["components_at_fault"].items()) or "none"),
             "", "| Cut | Time s | Risk | Verdict | Confidence |", "|---|---:|---:|---|---:|"]
    for t in report["transitions"]:
        lines.append(f"| {t['from_shot']} -> {t['to_shot']} | {t['cut_time']} | {t['risk']} "
                     f"| {t['verdict']} | {t['confidence']:.2f} |")
    for t in report["transitions"]:
        if t["verdict"] == "scene_change" or not (t["treatments"] or t["diagnostics"] or t["reasons"]):
            continue
        lines += ["", f"## {t['from_shot']} -> {t['to_shot']} ({t['verdict']}, risk {t['risk']})"]
        lines += [f"- {r}" for r in t["reasons"]]
        lines += [f"- [{d['severity']}] {d['message']}" for d in t["diagnostics"]]
        for item in t["treatments"]:
            lines.append(f"- Fix {item['priority']} `{item['type']}` ({item['component']}): {item['reason']} "
                         f"`{json.dumps(item['parameters'], sort_keys=True)}`")
    if report["scenes"]["findings"]:
        lines += ["", "## Scenes"] + [f"- [{f['severity']}] {f['message']}" for f in report["scenes"]["findings"]]
    lines += ["", "## Limitations"] + [f"- {text}" for text in report["limitations"]]
    return "\n".join(lines) + "\n"


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="continuity-editing", description="Analyse continuity across cuts in a shot list.")
    p.add_argument("input", help="analysis request JSON")
    p.add_argument("--profile-name", default=DEFAULT_PROFILE_NAME)
    p.add_argument("--profile-file", help="profile catalogue JSON (default: config/continuity-profiles.json)")
    p.add_argument("--format", choices=("json", "markdown"), default="json")
    p.add_argument("--output", help="write the report here instead of standard output")
    p.add_argument("--fail-on", choices=("needs_treatment", "reject"),
                   help="exit with status 1 when any cut reaches this verdict or worse")
    return p


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Exit 0 ok, 1 when --fail-on triggers, 2 for invalid input."""
    args = _parser().parse_args(argv)
    try:
        source = Path(args.input)
        try:
            data = json.loads(source.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise InputError(f"cannot read input: {exc}") from exc
        catalogue = Path(args.profile_file) if args.profile_file else DEFAULT_CONFIG
        if args.profile_file or (args.profile_name != DEFAULT_PROFILE_NAME and catalogue.is_file()):
            profile = load_profile(catalogue, args.profile_name)
        elif args.profile_name == DEFAULT_PROFILE_NAME:
            profile = default_profile()
        else:
            raise InputError(f"profile {args.profile_name!r} requires --profile-file or the bundled config")
        report = analyze(data, profile)
        if args.output and Path(args.output).resolve() == source.resolve():
            raise InputError("--output must not overwrite the input file")
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rendered = markdown_report(report) if args.format == "markdown" \
        else json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    if args.fail_on:
        worst = VERDICT_ORDER.index(args.fail_on)
        if any(VERDICT_ORDER.index(t["verdict"]) >= worst for t in report["transitions"]):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
