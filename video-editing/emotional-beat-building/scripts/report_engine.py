"""Command-line and report rendering entry point."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from .emotional_engine import analyze_project
from omniedit_common.reporting import render_json

def render_markdown(report: dict) -> str:
    intensity = report["intensity"]
    lines = [
        f"# Emotional Beat Building Report — {report['title']}", "",
        f"- Duration: {report['duration_seconds']:.3f} seconds",
        f"- Annotated beats: {report['beat_count']}",
        f"- Sequence shape: {report['progression']['sequence_shape']}",
        f"- Annotated-time weighted intensity: {intensity['duration_weighted_mean']:.2f}/10",
        f"- Annotation coverage: {intensity['annotation_coverage_ratio']:.1%}",
        f"- Annotated peak(s): {', '.join(report['progression'].get('annotated_peak_beats', [])) or 'n/a'}", "",
        "> Intensity and emotion labels are editorial annotations, not audience measurements.", "",
        "## Emotional beats", ""
    ]
    for beat in report["beats"]:
        lines.extend([
            f"### {beat['id']} — {', '.join(beat['emotions'])}",
            f"- Time: {beat['start_seconds']:.3f}–{beat['end_seconds']:.3f}s",
            f"- Intensity: {beat['intensity']:.1f}/10",
            f"- Narrative function: {beat.get('narrative_function', 'Not supplied')}",
            f"- Purpose: {beat.get('purpose', 'Not supplied')}",
            f"- Performance annotations: {len(beat.get('performance', []))}", ""
        ])
    if report.get("sections"):
        lines.extend(["## Sequence sections", ""])
        for section in report["sections"]:
            lines.append(f"- **{section['id']}** ({section['start_seconds']:.2f}–{section['end_seconds']:.2f}s): {section.get('purpose', 'No purpose supplied')}; beats: {', '.join(section['beat_ids']) or 'none'}")
    lines.extend(["", "## Transitions", ""])
    for item in report["transitions"]:
        lines.append(
            f"- **{item['from_beat']} → {item['to_beat']}**: {item['transition_type']} "
            f"(intensity Δ {item['intensity_delta']:+.1f}; gap {item['gap_seconds']:.2f}s)"
        )
        if item.get("profile_shift"):
            shift = item["profile_shift"]
            lines.append(f"  - Configured profile shift: valence {shift['valence_delta']:+.2f}, arousal {shift['arousal_delta']:+.2f}")
    lines.extend(["", "## Findings", ""])
    if not report["findings"]:
        lines.append("No configured structural review triggers were found.")
    for item in report["findings"]:
        lines.append(f"- **{item['severity'].upper()} — {item['code']}**: {item['message']}")
    lines.extend(["", "## Editorial review prompts", ""])
    for item in report["recommendations"]:
        lines.append(f"- **{item['finding_code']}**: {item['editorial_prompt']}")
    lines.extend(["", "## Limitations", ""])
    lines.extend(f"- {item}" for item in report["limitations"])
    lines.append("")
    return "\n".join(lines)

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyse a human-annotated emotional editing sequence.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--profiles", type=Path, help="Optional JSON file containing emotion profiles and diagnostics settings.")
    args = parser.parse_args(argv)
    try:
        project = json.loads(args.input.read_text(encoding="utf-8"))
        profiles, settings = None, {}
        if args.profiles:
            config = json.loads(args.profiles.read_text(encoding="utf-8"))
            if not isinstance(config, dict):
                raise ValueError("Profile configuration must be a JSON object.")
            profiles = config.get("default_emotions", {})
            settings = config.get("diagnostics", {})
        report = analyze_project(project, profiles, settings)
        rendered = render_json(report) if args.format == "json" else render_markdown(report)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered + ("" if rendered.endswith("\n") else "\n"), encoding="utf-8")
        else:
            print(rendered)
        return 0
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")

if __name__ == "__main__":
    raise SystemExit(main())
