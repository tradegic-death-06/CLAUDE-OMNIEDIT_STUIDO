"""Jump-cut analysis: measure every cut, rank the risk, recommend fixes, check cadence."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import cadence, scoring, treatments
from .errors import InputError
from .profiles import default_profile, load_profile, validate_profile
from .validation import validate_input

SCHEMA_VERSION = "1.0"
MIN_CONFIDENCE = 0.25
VERDICT_ORDER = ("clean", "continuous_edit", "deliberate_style", "acceptable", "ambiguous_jump",
                 "insufficient_annotation", "needs_treatment", "reject")
LIMITATIONS = (
    "The analysis works from supplied measurements and annotations; it does not read pixels or audio.",
    "Risk is a heuristic ranking of how likely a cut is to read as a glitch, not a measured audience response.",
    "Subject boxes must be measured on the delivered frame, after any reframing already applied.",
    "Word, breath and mid-word edge states come from the person or tool that annotated the cut.",
    "A recommended punch-in or crossfade is a starting value; play the cut before accepting it.",
)
DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config" / "jump-cut-profiles.json"


def _diagnostic(code: str, severity: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": severity, "message": message}


def analyze_transition(a: dict[str, Any], b: dict[str, Any], frame: dict[str, float],
                       intent: str, profile: dict[str, Any]) -> dict[str, Any]:
    """Analyse the cut from segment ``a`` into segment ``b``."""
    covers = list(b.get("cover_before", []))
    measures = scoring.measure_cut(a, b, frame)
    raw = scoring.components(a, b, measures, profile, intent)
    adjusted = scoring.apply_cover(raw, covers)
    score, coverage = scoring.risk(adjusted, profile, intent)
    confidence = round(coverage * min(a["annotation_confidence"], b["annotation_confidence"]), 3)
    diagnostics: list[dict[str, str]] = []
    reasons: list[str] = []
    tolerance = 0.5 / frame["fps"]
    removed = measures["removed_s"]
    continuous = removed is not None and abs(removed) <= tolerance
    overlap = removed is not None and removed < -tolerance
    tail, head = a.get("audio", {}).get("tail", {}), b.get("audio", {}).get("head", {})
    mid_word = "mid_word" in (tail.get("state"), head.get("state"))

    if measures["timeline_gap_s"] > tolerance:
        diagnostics.append(_diagnostic(
            "not_adjacent", "warning",
            f"{measures['timeline_gap_s']:.3f} s of timeline separates the two segments; this is not a direct cut."))
    if overlap:
        diagnostics.append(_diagnostic(
            "source_overlap", "error",
            f"The incoming segment starts {-removed:.3f} s before the outgoing one ends in the same "
            "source, so footage repeats."))
    if continuous:
        diagnostics.append(_diagnostic(
            "continuous_source", "info",
            "The source is continuous across this boundary, so no time is removed."))
    if mid_word:
        diagnostics.append(_diagnostic("cut_mid_word", "error", "The cut lands inside a spoken word."))
    if measures["same_setup"] is None:
        diagnostics.append(_diagnostic(
            "setup_unknown", "warning",
            "Neither setup_id nor source_id identifies the camera position; same-setup logic was skipped."))
    if "punch_in" in covers and (measures["scale_change"] is None
                                 or measures["scale_change"] < profile["visual"]["min_scale_change"]):
        diagnostics.append(_diagnostic(
            "declared_punch_in_not_measurable", "warning",
            "A punch-in is declared but the measured subject size change is below the profile minimum "
            f"of {profile['visual']['min_scale_change']:.0%}."))
    if raw["visual_pop"] is None:
        diagnostics.append(_diagnostic("no_picture_data", "info",
                                       "Subject or camera data is missing, so the picture was not scored."))
    if raw["audio_edge"] is None and raw["speech_integrity"] is None:
        diagnostics.append(_diagnostic("no_audio_data", "info",
                                       "Audio edge data is missing, so the sound was not scored."))

    hard_fail = mid_word or overlap
    if hard_fail:
        score = max(score, float(profile["thresholds"]["reject_at"]))
        reasons.append("Hard failure: " + ("cut inside a word" if mid_word else "repeated source footage") + ".")
    serious = [] if hard_fail or continuous else scoring.triggered(adjusted, profile, intent)
    if serious:
        score = max(score, float(profile["thresholds"]["treat_at"]))
        reasons.append("Serious on its own: " + ", ".join(
            f"{k} {adjusted[k]:.2f}" for k in serious) + ".")
    verdict = _verdict(score, confidence, continuous, hard_fail, raw, profile, intent, reasons)
    sa, sb = a.get("subject"), b.get("subject")
    direction = 0 if not (sa and sb) or abs(sb["height"] - sa["height"]) < 1e-9 \
        else (1 if sb["height"] > sa["height"] else -1)
    plan = [] if verdict in ("clean", "continuous_edit", "deliberate_style") \
        else treatments.build(a, b, frame, profile, measures, adjusted, intent, covers)
    return {
        "from_segment": a["id"], "to_segment": b["id"], "cut_time": round(a["end"], 6),
        "same_setup": measures["same_setup"], "scale_direction": direction, "covers": covers,
        "measures": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in measures.items()},
        "components": {k: (None if v is None else round(v, 3)) for k, v in raw.items()},
        "adjusted_components": {k: (None if v is None else round(v, 3)) for k, v in adjusted.items()},
        "risk": round(score, 1), "confidence": confidence, "verdict": verdict,
        "reasons": reasons, "diagnostics": diagnostics, "treatments": plan,
    }


def _verdict(score: float, confidence: float, continuous: bool, hard_fail: bool,
             raw: dict[str, float | None], profile: dict[str, Any], intent: str,
             reasons: list[str]) -> str:
    t = profile["thresholds"]
    if continuous:
        return "continuous_edit"
    if hard_fail:
        return "reject"
    if confidence < MIN_CONFIDENCE:
        reasons.append(f"Only {confidence:.0%} of the evidence is annotated.")
        return "insufficient_annotation"
    if score >= t["reject_at"]:
        return "reject"
    if score >= t["treat_at"]:
        return "needs_treatment"
    if intent == "stylistic":
        pop = raw["visual_pop"]
        if pop is None:
            return "insufficient_annotation"
        if pop >= t["style_min_pop"]:
            reasons.append("The jump is decisive enough to read as intentional.")
            return "deliberate_style"
        reasons.append("The jump is too small to read as a choice; commit to a larger change or hide it.")
        return "ambiguous_jump"
    return "clean" if score < t["clean_below"] else "acceptable"


def analyze(data: Any, profile: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate ``data`` and return the full report."""
    prof = validate_profile(profile)
    request = validate_input(data)
    segments, frame, intent = request["segments"], request["frame"], request["intent"]
    transitions = [analyze_transition(segments[i], segments[i + 1], frame, intent, prof)
                   for i in range(len(segments) - 1)]
    sequence = cadence.analyze(segments, transitions, prof)
    removed = sum(max(t["measures"]["removed_s"] or 0.0, 0.0) for t in transitions)
    duration = sum(s["duration"] for s in segments)
    counts = {v: sum(1 for t in transitions if t["verdict"] == v) for v in VERDICT_ORDER}
    worst = sorted(transitions, key=lambda t: t["risk"], reverse=True)[:3]
    warnings = ["No frame settings supplied; assumed 25 fps, 1920x1080."] if request["frame_assumed"] else []
    return {
        "schema_version": SCHEMA_VERSION, "project": request["project"], "intent": intent,
        "profile": prof["name"], "frame": frame, "segment_count": len(segments),
        "transition_count": len(transitions),
        "summary": {
            "verdict_counts": {k: v for k, v in counts.items() if v},
            "mean_risk": round(sum(t["risk"] for t in transitions) / len(transitions), 1),
            "highest_risk": [{"cut": f"{t['from_segment']}->{t['to_segment']}", "risk": t["risk"],
                              "verdict": t["verdict"]} for t in worst],
            "timeline_duration_s": round(duration, 3), "source_removed_s": round(removed, 3),
            "compression_ratio": round((duration + removed) / duration, 3)},
        "cadence": sequence, "transitions": transitions,
        "warnings": warnings, "limitations": list(LIMITATIONS),
    }


def markdown_report(report: dict[str, Any]) -> str:
    """Render ``report`` as a Markdown review sheet."""
    s = report["summary"]
    lines = [f"# Jump-cut analysis: {report['project']}", "",
             f"Intent `{report['intent']}`, profile `{report['profile']}`, "
             f"{report['segment_count']} segments, {report['transition_count']} cuts.", "",
             f"- Mean risk: {s['mean_risk']}",
             f"- Verdicts: " + ", ".join(f"{k} {v}" for k, v in s["verdict_counts"].items()),
             f"- Source time removed: {s['source_removed_s']} s "
             f"(compression x{s['compression_ratio']})", "",
             "| Cut | Time s | Risk | Verdict | Confidence |", "|---|---:|---:|---|---:|"]
    for t in report["transitions"]:
        lines.append(f"| {t['from_segment']} -> {t['to_segment']} | {t['cut_time']} | {t['risk']} "
                     f"| {t['verdict']} | {t['confidence']:.2f} |")
    for t in report["transitions"]:
        if not (t["treatments"] or t["diagnostics"] or t["reasons"]):
            continue
        lines += ["", f"## {t['from_segment']} -> {t['to_segment']} ({t['verdict']}, risk {t['risk']})"]
        lines += [f"- {r}" for r in t["reasons"]]
        lines += [f"- [{d['severity']}] {d['message']}" for d in t["diagnostics"]]
        for item in t["treatments"]:
            lines.append(f"- Fix {item['priority']} `{item['type']}`: {item['reason']} "
                         f"`{json.dumps(item['parameters'], sort_keys=True)}`")
    if report["cadence"]["findings"]:
        lines += ["", "## Cadence"] + [f"- [{f['severity']}] {f['message']}" for f in report["cadence"]["findings"]]
    lines += ["", "## Limitations"] + [f"- {text}" for text in report["limitations"]]
    return "\n".join(lines) + "\n"


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="jump-cut", description="Analyse jump cuts in a segment list.")
    p.add_argument("input", help="analysis request JSON")
    p.add_argument("--profile-name", default="talking_head")
    p.add_argument("--profile-file", help="profile catalogue JSON (default: config/jump-cut-profiles.json)")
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
        if args.profile_file or (args.profile_name != "talking_head" and catalogue.is_file()):
            profile = load_profile(catalogue, args.profile_name)
        elif args.profile_name == "talking_head":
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
