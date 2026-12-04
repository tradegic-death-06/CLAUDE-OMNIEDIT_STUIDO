"""CLI and Markdown/JSON report renderer for J-cut and L-cut analysis."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from .jl_engine import analyze_project
from omniedit_common.reporting import render_json

def render_markdown(report: dict) -> str:
    c = report["classification_counts"]
    lines = [
        f"# J-Cut and L-Cut Analysis — {report['title']}", "",
        f"- Sequence duration: {report['duration_seconds']:.3f}s",
        f"- Picture clips: {report['shot_count']}",
        f"- Audio segments: {report['audio_segment_count']}",
        f"- Picture transitions: {report['transition_count']}",
        f"- J cuts: {c['J']} | L cuts: {c['L']} | Combined J+L: {c['J+L']} | Straight/other: {c['NONE']}",
        f"- Non-contiguous picture boundaries: {c['NON_CONTIGUOUS']}", "",
        "> Classification is based on supplied audio-source annotations and timeline positions. It is not automatic media recognition.", "",
        "## Transition analysis", ""
    ]
    for tr in report["transitions"]:
        lines.append(f"### {tr['transition_id']} — {tr['classification']}")
        lines.append(f"- Picture cut: {tr['picture_cut_seconds']:.3f}s")
        lines.append(f"- Picture boundary contiguous: {tr['picture_boundary_is_contiguous']}")
        for item in tr["j_cuts"]:
            lines.append(f"- **J-cut** `{item['audio_segment_id']}` ({item['role']}): lead {item['lead']['duration_ms']:.1f}ms; audio continues {item['post_cut_continuation']['duration_ms']:.1f}ms after cut; source pre-roll check: {item['handle_sufficient']}")
        for item in tr["l_cuts"]:
            lines.append(f"- **L-cut** `{item['audio_segment_id']}` ({item['role']}): audio lags picture by {item['lag']['duration_ms']:.1f}ms; source post-roll check: {item['handle_sufficient']}")
        for item in tr["other_audio_bridges"]:
            lines.append(f"- Other-source bridge `{item['audio_segment_id']}` ({item['role']}); not classified as J/L.")
        if not tr["j_cuts"] and not tr["l_cuts"] and not tr["other_audio_bridges"]:
            lines.append("- No classified audio bridge.")
        lines.append("")
    lines.extend(["## Findings", ""])
    if not report["findings"]:
        lines.append("No configured review triggers were raised.")
    for item in report["findings"]:
        lines.append(f"- **{item['severity'].upper()} — {item['code']}**: {item['message']}")
    lines.extend(["", "## Editorial review prompts", ""])
    for item in report["recommendations"]:
        lines.append(f"- **{item['transition_id']} ({item['classification']})**: {item['editorial_prompt']}")
    lines.extend(["", "## Limitations", ""])
    lines.extend(f"- {item}" for item in report["limitations"])
    return chr(10).join(lines) + chr(10)

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="J/L cut project JSON")
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--settings", type=Path, help="Optional JSON diagnostic settings")
    args = parser.parse_args(argv)
    try:
        project = json.loads(args.input.read_text(encoding="utf-8"))
        settings = json.loads(args.settings.read_text(encoding="utf-8")) if args.settings else None
        report = analyze_project(project, settings)
        output = render_json(report) if args.format == "json" else render_markdown(report)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output, encoding="utf-8")
        else:
            print(output, end="")
        return 0
    except (OSError, json.JSONDecodeError, ValueError, TypeError, KeyError) as exc:
        parser.exit(2, f"error: {exc}" + chr(10))

if __name__ == "__main__":
    raise SystemExit(main())
