#!/usr/bin/env python3
"""Generate auditable split-edit reports from timeline JSON."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
try:
    from .transition_engine import validate_project,classify_transitions
    from .timeline_engine import inspect_timeline
    from .audio_overlap_engine import analyze_audio_overlaps
    from .dialogue_continuity_engine import analyze_dialogue
    from .visual_continuity_engine import analyze_visual_continuity
    from .transition_timing_engine import compare_candidate_offsets
    from .scene_boundary_engine import analyze_scene_bridges
    from .diagnostics_engine import diagnose
    from .recommendation_engine import build_recommendations
except ImportError:
    from transition_engine import validate_project,classify_transitions
    from timeline_engine import inspect_timeline
    from audio_overlap_engine import analyze_audio_overlaps
    from dialogue_continuity_engine import analyze_dialogue
    from visual_continuity_engine import analyze_visual_continuity
    from transition_timing_engine import compare_candidate_offsets
    from scene_boundary_engine import analyze_scene_bridges
    from diagnostics_engine import diagnose
    from recommendation_engine import build_recommendations
def analyze_project(project,profile=None):
    timeline=validate_project(project); tol=float((profile or {}).get("boundary_tolerance_seconds",0.001))
    transitions=classify_transitions(timeline,tol); integrity=inspect_timeline(timeline,tol)
    overlaps=analyze_audio_overlaps(timeline["audio_segments"],tol); dialogue=analyze_dialogue(transitions,timeline["audio_segments"])
    visual=analyze_visual_continuity(timeline,transitions); bridges=analyze_scene_bridges(timeline,transitions)
    findings=diagnose(timeline,transitions,integrity,dialogue,overlaps,bridges,profile)
    counts={k:sum(t["classification"]==k for t in transitions) for k in ("j_cut","l_cut","combined_jl_cut","straight_cut","no_picture_boundary")}
    return {"report_version":"1.0","project_title":timeline["title"],"summary":{"picture_clip_count":len(timeline["picture_clips"]),"audio_segment_count":len(timeline["audio_segments"]),"transition_count":len(transitions),"j_cut_count":counts["j_cut"],"l_cut_count":counts["l_cut"],"combined_count":counts["combined_jl_cut"],"straight_cut_count":counts["straight_cut"],"invalid_boundary_count":counts["no_picture_boundary"]},"transitions":transitions,"timeline_integrity":integrity,"audio_overlaps":overlaps["overlaps"],"dialogue_analysis":dialogue,"visual_continuity":visual,"scene_bridges":bridges,"candidate_comparisons":compare_candidate_offsets(transitions,timeline["candidate_offsets"]),"findings":findings,"recommendations":build_recommendations(findings),"interpretation_policy":["Classification uses explicit clip association and sequence-relative intervals.","Temporal overlap is not proof of masking or poor mix quality.","The engine does not inspect source media or verify sync.","Findings are review prompts, not automatic edit instructions."]}
def render_markdown(report):
    s=report["summary"]; lines=[f"# Split-Edit Report — {report['project_title']}","","## Summary","",f"- Picture clips: {s['picture_clip_count']}",f"- Audio segments: {s['audio_segment_count']}",f"- Picture boundaries: {s['transition_count']}",f"- J-cuts: {s['j_cut_count']}",f"- L-cuts: {s['l_cut_count']}",f"- Combined J+L: {s['combined_count']}",f"- Straight cuts: {s['straight_cut_count']}","","## Transition analysis",""]
    for t in report["transitions"]: lines.append(f"- {t['from_clip']} -> {t['to_clip']} at {t['picture_cut_seconds']:.3f}s: {t['classification']}; incoming lead {t['incoming_audio_lead_seconds']:.3f}s; outgoing tail {t['outgoing_audio_tail_seconds']:.3f}s.")
    lines += ["","## Dialogue continuity",""]
    for b in report["dialogue_analysis"]["boundaries"]: lines.append(f"- {b['from_clip']} -> {b['to_clip']}: outgoing {b['outgoing_speakers']}; incoming {b['incoming_speakers']}; handoff overlap: {b['dialogue_handoff_overlap']}.")
    lines += ["","## Findings",""]
    if not report["findings"]: lines.append("No configured diagnostics were triggered.")
    for f in report["findings"]: lines.append(f"- {f['severity'].upper()} — {f['code']}: {f['message']}")
    lines += ["","## Editorial review options",""]
    for r in report["recommendations"]:
        lines += [f"### {r['finding_code']}",r["objective"]]; lines.extend(f"- {x}" for x in r["review_options"]); lines.append(f"- Caution: {r['caution']}")
    lines += ["","## Interpretation policy",""]; lines.extend(f"- {x}" for x in report["interpretation_policy"])
    return "\n".join(lines).rstrip()+"\n"
def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("input",type=Path); parser.add_argument("--format",choices=("json","markdown"),default="json"); parser.add_argument("--profile",type=Path); parser.add_argument("--profile-name",default="neutral"); parser.add_argument("--output",type=Path); args=parser.parse_args(argv)
    try:
        project=json.loads(args.input.read_text(encoding="utf-8")); profile=None
        if args.profile:
            data=json.loads(args.profile.read_text(encoding="utf-8")); profiles=data.get("profiles",data)
            if args.profile_name not in profiles: raise ValueError(f"Unknown profile: {args.profile_name}")
            profile=profiles[args.profile_name]
        report=analyze_project(project,profile); content=json.dumps(report,indent=2,ensure_ascii=False)+"\n" if args.format=="json" else render_markdown(report)
        if args.output: args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(content,encoding="utf-8")
        else: sys.stdout.write(content)
        return 0
    except (OSError,ValueError,TypeError,KeyError,json.JSONDecodeError) as exc:
        print(f"error: {exc}",file=sys.stderr); return 2
if __name__=="__main__": raise SystemExit(main())
