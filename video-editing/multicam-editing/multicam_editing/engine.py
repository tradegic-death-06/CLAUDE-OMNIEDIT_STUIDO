"""Multicam analysis: measure every angle switch, rank the risk, recommend fixes, check the programme."""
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
DEFAULT_PROFILE_NAME = "interview_panel"
VERDICT_ORDER = ("no_switch", "clean", "acceptable", "insufficient_annotation",
                 "needs_treatment", "reject")
LIMITATIONS = (
    "The analysis works from supplied annotations and measurements; it does not read pixels or audio.",
    "Sync figures are the uncertainty and drift you supply; the tool does not measure sync itself.",
    "Risk is a heuristic ranking of how likely a switch is to look or sound wrong, not a measured audience response.",
    "Speaker visibility comes from the subjects listed per angle; it cannot tell whether the face is usable.",
    "Swap suggestions only re-score annotated angles; play the cut before accepting any of them.",
)
DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config" / "multicam-profiles.json"


def _diagnostic(code: str, severity: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": severity, "message": message}


def _round(value: Any) -> Any:
    if isinstance(value, float):
        return round(value, 4)
    if isinstance(value, dict):
        return {k: _round(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_round(v) for v in value]
    return value


def analyze_transition(a_seg: dict[str, Any], b_seg: dict[str, Any], angles: dict[str, Any],
                       speech: list[dict[str, Any]] | None, frame: dict[str, float], intent: str,
                       profile: dict[str, Any]) -> dict[str, Any]:
    """Analyse the switch from segment ``a_seg`` into segment ``b_seg``."""
    covers = list(b_seg["covers"])
    base = {"from_segment": a_seg["id"], "to_segment": b_seg["id"], "from_angle": a_seg["angle"],
            "to_angle": b_seg["angle"], "cut_time": round(a_seg["end"], 6), "covers": covers}
    empty = {k: None for k in scoring.COMPONENTS}
    if a_seg["angle"] == b_seg["angle"]:
        return {**base, "measures": {}, "components": empty, "adjusted_components": dict(empty),
                "not_applicable": [], "risk": 0.0, "confidence": 1.0, "verdict": "no_switch",
                "reasons": [], "treatments": [],
                "diagnostics": [_diagnostic("same_angle", "info",
                                            f"Both segments use {a_seg['angle']}; there is no switch to score. "
                                            "Merge them unless the split is deliberate.")]}
    raw, not_applicable, measures = scoring.components(a_seg, b_seg, angles, speech, profile, frame["fps"])
    adjusted = scoring.apply_cover(raw, covers)
    score, coverage = scoring.risk(adjusted, not_applicable, profile, intent)
    a_angle, b_angle = angles[a_seg["angle"]], angles[b_seg["angle"]]
    confidence = round(coverage * min(a_angle["annotation_confidence"], b_angle["annotation_confidence"]), 3)
    t = profile["thresholds"]
    diagnostics: list[dict[str, str]] = []
    reasons: list[str] = []
    gap = round(b_seg["start"] - a_seg["end"], 6)
    if gap > 0.5 / frame["fps"]:
        diagnostics.append(_diagnostic("not_adjacent", "warning",
                                       f"{gap:.3f} s of timeline separates the two segments; this is not a direct cut."))
    if raw["axis"] is None and (a_angle.get("axis_side") is None or b_angle.get("axis_side") is None):
        diagnostics.append(_diagnostic("axis_unknown", "warning",
                                       "An angle does not declare axis_side; the 180 degree rule was not checked."))
    if raw["sync"] is None:
        diagnostics.append(_diagnostic("sync_unknown", "warning",
                                       f"Angle {b_angle['id']} has no sync data; its sync was not scored."))
    if raw["eyeline"] is None and "eyeline" not in not_applicable:
        diagnostics.append(_diagnostic("eyeline_unknown", "warning",
                                       "A shot/reverse-shot pair is cut but an angle has no look; the look match was not scored."))
    if speech is None:
        diagnostics.append(_diagnostic("speech_unknown", "info",
                                       "No speech timeline supplied; speaker coverage was not scored."))
    hard = [k for k in ("availability", "sync") if (adjusted[k] or 0.0) >= t["hard_fail_at"]]
    if hard:
        score = max(score, float(t["reject_at"]))
        reasons.append("Hard failure: " + ", ".join(hard) + " is at or above the hard-fail limit.")
    serious = [] if hard else scoring.triggered(adjusted, profile, intent)
    if serious:
        score = max(score, float(t["treat_at"]))
        reasons.append("Serious on its own: " + ", ".join(f"{k} {adjusted[k]:.2f}" for k in serious) + ".")
    if hard:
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
    plan = [] if verdict in ("clean", "acceptable", "insufficient_annotation") else treatments.build(
        a_seg, b_seg, angles, speech, profile, intent, frame["fps"], measures, adjusted, score)
    return {**base, "measures": _round(measures),
            "components": {k: None if v is None else round(v, 3) for k, v in raw.items()},
            "adjusted_components": {k: None if v is None else round(v, 3) for k, v in adjusted.items()},
            "not_applicable": not_applicable, "risk": round(score, 1), "confidence": confidence,
            "verdict": verdict, "reasons": reasons, "diagnostics": diagnostics, "treatments": plan}


def analyze(data: Any, profile: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate ``data`` and return the full report."""
    prof = validate_profile(profile)
    request = validate_input(data)
    segments, angles, speech = request["segments"], request["angles"], request["speech"]
    frame, intent = request["frame"], request["intent"]
    transitions = [analyze_transition(segments[i], segments[i + 1], angles, speech, frame, intent, prof)
                   for i in range(len(segments) - 1)]
    program = sequence.analyze(segments, transitions, angles, speech, prof, frame["fps"])
    counts = {v: sum(1 for t in transitions if t["verdict"] == v) for v in VERDICT_ORDER}
    scored = [t for t in transitions if t["verdict"] != "no_switch"]
    worst = sorted(scored, key=lambda t: t["risk"], reverse=True)[:3]
    by_component: dict[str, int] = {}
    for t in scored:
        for key in scoring.COMPONENTS:
            if (t["adjusted_components"].get(key) or 0.0) >= prof["thresholds"]["component_treat_at"]:
                by_component[key] = by_component.get(key, 0) + 1
    events = program["speaker_events"]
    warnings = ["No frame rate supplied; assumed 25 fps."] if request["frame_assumed"] else []
    if not scored:
        warnings.append("Every segment uses the same angle as the one before, so no switch was scored.")
    return {
        "schema_version": SCHEMA_VERSION, "project": request["project"], "intent": intent,
        "profile": prof["name"], "frame": frame, "angle_count": len(angles),
        "segment_count": len(segments), "transition_count": len(transitions),
        "summary": {
            "verdict_counts": {k: v for k, v in counts.items() if v},
            "scored_cuts": len(scored),
            "mean_risk": round(sum(t["risk"] for t in scored) / len(scored), 1) if scored else 0.0,
            "components_at_fault": dict(sorted(by_component.items())),
            "highest_risk": [{"cut": f"{t['from_segment']}->{t['to_segment']}", "risk": t["risk"],
                              "verdict": t["verdict"]} for t in worst],
            "speaker_turns": len(events),
            "speaker_turns_late": sum(1 for e in events if e["shown"] and e["lag_s"] > prof["speaker"]["lag_tolerance_s"]),
            "speaker_turns_missed": sum(1 for e in events if not e["shown"])},
        "program": program, "transitions": transitions,
        "warnings": warnings, "limitations": list(LIMITATIONS),
    }


def markdown_report(report: dict[str, Any]) -> str:
    """Render ``report`` as a Markdown review sheet."""
    s = report["summary"]
    lines = [f"# Multicam analysis: {report['project']}", "",
             f"Intent `{report['intent']}`, profile `{report['profile']}`, "
             f"{report['angle_count']} angles, {report['segment_count']} segments, "
             f"{report['transition_count']} cuts, {report['program']['duration_s']} s.", "",
             f"- Mean risk (scored cuts): {s['mean_risk']}",
             "- Verdicts: " + ", ".join(f"{k} {v}" for k, v in s["verdict_counts"].items()),
             "- Components at fault: " + (", ".join(f"{k} {v}" for k, v in s["components_at_fault"].items()) or "none"),
             f"- Speaker turns: {s['speaker_turns']} ({s['speaker_turns_late']} late, {s['speaker_turns_missed']} never shown)",
             "", "| Cut | Time s | Risk | Verdict | Confidence |", "|---|---:|---:|---|---:|"]
    for t in report["transitions"]:
        lines.append(f"| {t['from_segment']} -> {t['to_segment']} ({t['from_angle']} -> {t['to_angle']}) "
                     f"| {t['cut_time']} | {t['risk']} | {t['verdict']} | {t['confidence']:.2f} |")
    for t in report["transitions"]:
        if t["verdict"] == "no_switch" or not (t["treatments"] or t["diagnostics"] or t["reasons"]):
            continue
        lines += ["", f"## {t['from_segment']} -> {t['to_segment']} ({t['verdict']}, risk {t['risk']})"]
        lines += [f"- {r}" for r in t["reasons"]]
        lines += [f"- [{d['severity']}] {d['message']}" for d in t["diagnostics"]]
        for item in t["treatments"]:
            lines.append(f"- Fix {item['priority']} `{item['type']}` ({item['component']}): {item['reason']} "
                         f"`{json.dumps(item['parameters'], sort_keys=True)}`")
    usage = report["program"]["angle_usage"]
    lines += ["", "## Angle usage"] + [f"- {k}: {v['seconds']} s ({v['share']:.0%}, {v['segments']} segments)"
                                       for k, v in usage.items()]
    if report["program"]["findings"]:
        lines += ["", "## Programme"] + [f"- [{f['severity']}] {f['message']}" for f in report["program"]["findings"]]
    lines += ["", "## Limitations"] + [f"- {text}" for text in report["limitations"]]
    return "\n".join(lines) + "\n"


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="multicam-editing", description="Analyse angle switches in a multicam programme.")
    p.add_argument("input", help="analysis request JSON")
    p.add_argument("--profile-name", default=DEFAULT_PROFILE_NAME)
    p.add_argument("--profile-file", help="profile catalogue JSON (default: config/multicam-profiles.json)")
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
