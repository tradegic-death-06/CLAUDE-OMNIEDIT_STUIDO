#!/usr/bin/env python3
"""Run the pacing analysis pipeline and write JSON/Markdown reports."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from omniedit_common.reporting import render_json
from typing import Any, Dict
try:
    from .timeline_engine import normalize_timeline, timeline_summary
    from .rhythm_engine import analyze_rhythm
    from .tempo_engine import analyze_tempo
    from .music_engine import analyze_music
    from .performance_engine import analyze_performance
    from .pacing_diagnostics import diagnose
    from .recommendation_engine import build_recommendations, compare_cut_alternatives
except ImportError:
    from timeline_engine import normalize_timeline, timeline_summary
    from rhythm_engine import analyze_rhythm
    from tempo_engine import analyze_tempo
    from music_engine import analyze_music
    from performance_engine import analyze_performance
    from pacing_diagnostics import diagnose
    from recommendation_engine import build_recommendations, compare_cut_alternatives

def analyze_project(project: Dict[str,Any], profile: Dict[str,Any] | None=None) -> Dict[str,Any]:
    if not isinstance(project,dict): raise ValueError("Project input must be an object")
    timeline=normalize_timeline(project)
    rhythm=analyze_rhythm(timeline)
    tempo=analyze_tempo(timeline,project.get("sections"),project.get("analysis_window_seconds",15.0))
    music=analyze_music(timeline,project.get("music"))
    performance=analyze_performance(timeline,project.get("performance_markers"),
        project.get("performance_boundary_window_seconds",0.35))
    findings=diagnose(timeline,rhythm,tempo,music,performance,profile)
    alternatives=compare_cut_alternatives(timeline,project.get("cut_alternatives",[]),music,performance)
    return {"report_version":"2.0","project_title":timeline["title"],
        "timeline_summary":timeline_summary(timeline),"timeline":timeline,
        "rhythm_analysis":rhythm,"tempo_analysis":tempo,"music_alignment":music,
        "performance_timing":performance,"cut_alternative_comparison":alternatives,
        "findings":findings,"recommendations":build_recommendations(findings),
        "interpretation_policy":["Statistics describe supplied timeline and annotation metadata; they do not establish artistic quality.",
            "Tempo maps, phrase markers, accents and performance events are user-supplied; the toolkit does not inspect media.",
            "Cut alternatives are compared by measurable context, not ranked by taste or emotional correctness.",
            "Editorial recommendations are options for human review, never automatic edits.",
            "Emotion, tension, clarity, performance quality, musical feel and narrative meaning require contextual human assessment."]}

def render_markdown(report: Dict[str,Any]) -> str:
    summary=report["timeline_summary"]; rhythm=report["rhythm_analysis"]
    music=report["music_alignment"]; performance=report["performance_timing"]
    lines=[f"# Pacing and Rhythm Report — {report['project_title']}","",
        "## Timeline summary","",f"- Shots: {summary['shot_count']}",
        f"- Cuts: {summary['cut_count']}",f"- Sequence duration: {summary['sequence_duration_seconds']:.3f} s",
        f"- Cuts per minute: {summary['cuts_per_minute']:.3f}",
        f"- Mean shot duration: {summary['mean_shot_duration_seconds']:.3f} s","",
        "## Rhythm analysis","",f"- Pattern: {rhythm['pattern']}",f"- Trend: {rhythm['trend']}",
        f"- Mean cut interval: {rhythm['mean_interval_seconds']}",
        f"- Possible alternating pattern: {bool((rhythm.get('alternation') or {}).get('possible_alternation'))}",
        f"- Clustered runs: {rhythm.get('cluster_count',0)}","",
        "## Musical timing","",f"- Supplied music metadata: {music.get('available',False)}"]
    if music.get("available"):
        lines += [f"- Tempo segments: {len(music['tempo_map'])}",f"- Meter segments: {len(music['meter_map'])}",f"- Default meter: {music['meter']['beats_per_bar']}/{music['meter']['unit']}",
            f"- Subdivision: {music['subdivision']}",f"- Annotated phrases: {len(music['phrase_annotations'])}",
            f"- Tempo transitions: {len(music['tempo_transitions'])}"]
    lines += ["","## Performance timing","",f"- Annotated events: {performance['marker_count']}",
        f"- Events near cuts: {len(performance['markers_near_cut'])}",
        f"- Cuts inside annotated events: {len(performance['cuts_inside_annotated_events'])}","",
        "## Cut alternative comparisons",""]
    if report["cut_alternative_comparison"]:
        for candidate in report["cut_alternative_comparison"]:
            lines.append(f"- **{candidate['id']}** at {candidate['cut_time_seconds']:.3f}s — {candidate['review_note']}")
    else: lines.append("No alternative cut positions supplied.")
    lines += ["","## Findings",""]
    if not report["findings"]:
        lines.append("No configured diagnostic conditions were triggered. This is not a creative-quality certification.")
    for item in report["findings"]:
        lines.append(f"- **{item['severity'].upper()} — {item['code']}**: {item['message']}")
    lines += ["","## Editorial review options",""]
    for item in report["recommendations"]:
        lines += [f"### {item['finding_code']}",item["objective"]]
        lines.extend(f"- {option}" for option in item["review_options"])
        lines += [f"- Caution: {item['caution']}",""]
    lines += ["## Interpretation policy",""]
    lines.extend(f"- {policy}" for policy in report["interpretation_policy"])
    return "\n".join(lines).rstrip()+"\n"

def load_json(path: Path) -> Dict[str,Any]:
    try: value=json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc: raise ValueError(f"Input file does not exist: {path}") from exc
    except json.JSONDecodeError as exc: raise ValueError(f"Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    if not isinstance(value,dict): raise ValueError("JSON root must be an object")
    return value

def main(argv: list[str] | None=None) -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,help="Pacing project JSON")
    parser.add_argument("--profile",type=Path,help="Optional profile collection or profile JSON")
    parser.add_argument("--profile-name",default="neutral")
    parser.add_argument("--format",choices=("json","markdown"),default="json")
    parser.add_argument("--output",type=Path,help="Output file; stdout when omitted")
    args=parser.parse_args(argv)
    try:
        project=load_json(args.input); profile=load_json(args.profile) if args.profile else None
        if profile and isinstance(profile.get("profiles"),dict):
            if args.profile_name not in profile["profiles"]: raise ValueError(f"Unknown profile name: {args.profile_name}")
            profile=profile["profiles"][args.profile_name]
        report=analyze_project(project,profile)
        rendered=render_json(report) if args.format=="json" else render_markdown(report)
        if args.output:
            args.output.parent.mkdir(parents=True,exist_ok=True)
            args.output.write_text(rendered,encoding="utf-8")
        else: sys.stdout.write(rendered)
        return 0
    except (ValueError,OSError,TypeError,KeyError) as exc:
        print(f"error: {exc}",file=sys.stderr); return 2

if __name__=="__main__": raise SystemExit(main())
