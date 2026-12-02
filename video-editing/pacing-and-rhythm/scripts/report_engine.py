#!/usr/bin/env python3
"""Run the pacing analysis pipeline and write JSON/Markdown reports."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from typing import Any, Dict
try:
    from .timeline_engine import normalize_timeline, timeline_summary
    from .rhythm_engine import analyze_rhythm
    from .tempo_engine import analyze_tempo
    from .music_engine import analyze_music
    from .performance_engine import analyze_performance
    from .pacing_diagnostics import diagnose
    from .recommendation_engine import build_recommendations
except ImportError:
    from timeline_engine import normalize_timeline, timeline_summary
    from rhythm_engine import analyze_rhythm
    from tempo_engine import analyze_tempo
    from music_engine import analyze_music
    from performance_engine import analyze_performance
    from pacing_diagnostics import diagnose
    from recommendation_engine import build_recommendations

def analyze_project(project: Dict[str, Any], profile: Dict[str, Any] | None=None) -> Dict[str, Any]:
    timeline=normalize_timeline(project); rhythm=analyze_rhythm(timeline)
    tempo=analyze_tempo(timeline,project.get("sections"),float(project.get("analysis_window_seconds",15.0)))
    music=analyze_music(timeline,project.get("music"))
    performance=analyze_performance(timeline,project.get("performance_markers"),
        float(project.get("performance_boundary_window_seconds",0.35)))
    findings=diagnose(timeline,rhythm,tempo,music,performance,profile)
    return {"report_version":"1.0","project_title":timeline["title"],
        "timeline_summary":timeline_summary(timeline),"timeline":timeline,
        "rhythm_analysis":rhythm,"tempo_analysis":tempo,"music_alignment":music,
        "performance_timing":performance,"findings":findings,
        "recommendations":build_recommendations(findings),
        "interpretation_policy":["Statistics describe supplied timeline metadata; they do not establish artistic quality.",
            "Editorial recommendations are options for human review, not automatic edits.",
            "Emotion, tension, clarity, performance quality, and musical feel require contextual human assessment."]}

def render_markdown(report: Dict[str, Any]) -> str:
    s=report["timeline_summary"]
    lines=[f"# Pacing and Rhythm Report — {report['project_title']}","","## Timeline summary","",
        f"- Shots: {s['shot_count']}",f"- Cuts: {s['cut_count']}",
        f"- Sequence duration: {s['sequence_duration_seconds']:.3f} s",
        f"- Cuts per minute: {s['cuts_per_minute']:.3f}",
        f"- Mean shot duration: {s['mean_shot_duration_seconds']:.3f} s","",
        "## Rhythm analysis","",f"- Pattern: {report['rhythm_analysis']['pattern']}",
        f"- Trend: {report['rhythm_analysis']['trend']}",
        f"- Mean cut interval: {report['rhythm_analysis']['mean_interval_seconds']}","","## Findings",""]
    if not report["findings"]:
        lines.append("No configured diagnostic conditions were triggered. This is not a creative-quality certification.")
    for item in report["findings"]:
        lines.append(f"- **{item['severity'].upper()} — {item['code']}**: {item['message']}")
    lines += ["","## Editorial review options",""]
    for item in report["recommendations"]:
        lines += [f"### {item['finding_code']}",item["objective"]]
        lines.extend(f"- {x}" for x in item["review_options"])
        lines += [f"- Caution: {item['caution']}",""]
    lines += ["## Limitations",""]
    lines.extend(f"- {x}" for x in report["interpretation_policy"])
    return "\n".join(lines).rstrip()+"\n"

def load_json(path: Path) -> Dict[str, Any]:
    try: value=json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc: raise ValueError(f"Input file does not exist: {path}") from exc
    except json.JSONDecodeError as exc: raise ValueError(f"Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    if not isinstance(value,dict): raise ValueError("JSON root must be an object")
    return value

def main(argv: list[str] | None=None) -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,help="Pacing project JSON")
    parser.add_argument("--profile",type=Path,help="Optional profile collection or profile JSON")
    parser.add_argument("--profile-name",default="neutral",help="Profile name when --profile is a collection")
    parser.add_argument("--format",choices=("json","markdown"),default="json")
    parser.add_argument("--output",type=Path,help="Output file; stdout when omitted")
    args=parser.parse_args(argv)
    try:
        project=load_json(args.input); profile=load_json(args.profile) if args.profile else None
        if profile and isinstance(profile.get("profiles"),dict):
            if args.profile_name not in profile["profiles"]: raise ValueError(f"Unknown profile name: {args.profile_name}")
            profile=profile["profiles"][args.profile_name]
        report=analyze_project(project,profile)
        rendered=json.dumps(report,indent=2,ensure_ascii=False)+"\n" if args.format=="json" else render_markdown(report)
        if args.output:
            args.output.parent.mkdir(parents=True,exist_ok=True)
            args.output.write_text(rendered,encoding="utf-8")
        else: sys.stdout.write(rendered)
        return 0
    except (ValueError,OSError,TypeError) as exc:
        print(f"error: {exc}",file=sys.stderr); return 2

if __name__=="__main__": raise SystemExit(main())
