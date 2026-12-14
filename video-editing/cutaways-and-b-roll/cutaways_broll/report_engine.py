"""Stable JSON and Markdown rendering."""
from __future__ import annotations

from omniedit_common.reporting import render_json


def to_json(report: dict, indent: int = 2) -> str:
    return render_json(report, indent=indent)


def to_markdown(report: dict) -> str:
    p, s = report["project"], report["summary"]
    lines = [f"# Cutaway and B-roll plan: {p['title']}", "", f"Profile: `{p['profile']}`", "",
             f"- Inserts: {s['inserts']} across {s['windows']} planned window(s); filled {s['windows_filled']}",
             f"- Window coverage: {'n/a' if s['window_coverage'] is None else format(s['window_coverage'], '.0%')}",
             f"- Findings: {s['errors']} error(s), {s['warnings']} warning(s)", "", "## Timeline", ""]
    if not report["timeline"]:
        lines.append("No inserts recommended.")
    for i in report["timeline"]:
        lines += [f"### {i['start']:.2f}-{i['end']:.2f}s  {i['asset_id']} → {i['segment_id']} ({i['grade']}, {i['score']:.0f}/100)",
                  f"- Source: {i['source_in']:.2f}-{i['source_out']:.2f}s, hold {i['hold']:.2f}s, confidence {i['confidence']:.0%}"]
        if i["covers_edit_points"] is not None:
            lines.append(f"- Covers edit point(s): {'yes' if i['covers_edit_points'] else 'NO'}")
        for t in i["treatment_notes"]:
            lines.append(f"- Treatment: {t}")
        for w in i["warnings"]:
            lines.append(f"- Note: {w}")
        lines.append("")
    lines += ["## Segments", ""]
    for seg in report["segments"]:
        lines.append(f"- {seg['segment_id']} ({seg['start']:.1f}-{seg['end']:.1f}s): {seg['status']}, cover {seg['cover_ratio']:.0%}")
        for w in seg["windows"]:
            if w["gap"]:
                lines.append(f"  - {w['window_id']}: GAP — {w['gap']['reason']}; need {w['gap']['suggested_shot']}")
            for b in w["blocked"]:
                lines.append(f"  - blocked {b['asset_id']}: {'; '.join(b['reasons'])}")
    lines += ["", "## Findings", ""]
    lines += [f"- [{f['severity']}] {f['code']}: {f['message']}" for f in report["findings"]] or ["- None."]
    lines += ["", "> Metadata only: no video was inspected and no claim was independently verified.", ""]
    return "\n".join(lines)
