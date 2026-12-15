"""JSON and Markdown rendering."""
from __future__ import annotations

from omniedit_common.reporting import render_json


def to_json(report: dict) -> str:
    return render_json(report)


def _c(v):
    return "n/a" if v is None else f"{v:.3f}"


def markdown_report(r: dict) -> str:
    lines = [f"# Smash-cut analysis: {r['project']}", "",
             f"Profile: {r['profile']} | Shots: {r['shot_count']} | Transitions: {r['transition_count']}", "", "## Summary"]
    lines += [f"- {k.replace('_', ' ').title()}: {v}" for k, v in r["summary"].items()]
    if r["findings"]:
        lines += ["", "## Sequence findings"] + [f"- [{f['severity']}] {f['code']}: {f['message']}" for f in r["findings"]]
    lines += ["", "## Transition diagnostics"]
    for t in r["transitions"]:
        lines += [f"### {t['from_shot']} → {t['to_shot']} at {t['cut_time']:.3f}s",
                  f"- Verdict: {t['verdict']} | Score: {t['score']}/100 | Confidence: {t['confidence']} (annotation coverage {t['coverage']})",
                  "- Components: " + ", ".join(f"{k} {_c(v)}" for k, v in t["components"].items()),
                  "- Reasons: " + (", ".join(t["reasons"]) or "No strong contrast signal"),
                  "- Recommendation: " + t["recommendation"]]
        for d in t["diagnostics"]:
            lines.append(f"- [{d['severity']}] {d['code']}: {d['message']}")
        for x in t["treatments"]:
            lines.append(f"- Treatment: {x}")
        lines += ["- Timing alternatives: " + ", ".join(
            f"{o['cut_time']:.3f}s" + (" (needs handle)" if o["needs_handle"] else "") for o in t["timing_options"]), ""]
    lines += ["## Limitations"] + ["- " + x for x in r["limitations"]]
    return "\n".join(lines) + "\n"
