"""JSON/Markdown command-line report renderer."""
import argparse
import json
import sys
from pathlib import Path

from omniedit_common.cli import add_output_arguments, emit_text
from omniedit_common.reporting import render_json

from .match_engine import analyze_sequence
from .profiles import load_settings

FAIL_LEVELS = {"weak": ("weak_match", "critical_mismatch", "insufficient_evidence"),
               "critical": ("critical_mismatch",)}


def render_markdown(r):
    lines = [f'# {r["title"]}', "", f'Profile: **{r["profile"]}**', f'Boundaries: **{r["candidate_count"]}**',
             "Verdicts: " + ", ".join(f"{k} {v}" for k, v in r["summary"]["verdict_counts"].items()),
             f'Mean score: {r["summary"]["mean_score"]:.3f}']
    for c in r["candidates"]:
        lines += ["", f'## {c["boundary"]} — {c["verdict"]}', f'- Overall: {c["overall_score"]:.3f}',
                  f'- Confidence: {c["confidence"]:.3f}', f'- Match kind: {c["match_kind"] or "none"}',
                  "- Strong dimensions: " + (", ".join(c["strong_dimensions"]) or "none"), "",
                  "| Dimension | Score | Status | Reason |", "|---|---:|---|---|"]
        lines += [f'| {k} | {v["score"] if v["score"] is not None else "—"} | {v["status"]} | {v["reason_code"]} |'
                  for k, v in c["dimensions"].items()]
        lines += ["", "### Diagnostics"] + [f'- **{x["code"]}** ({x["severity"]}): {x["message"]}' for x in c["diagnostics"]]
        if c["adjustments"]:
            lines += ["", "### Adjustments"] + [f'- `{x["type"]}` {json.dumps(x["parameters"], sort_keys=True)}: {x["reason"]}'
                                                 for x in c["adjustments"]]
    lines += ["", "## Limits"] + ["- " + x for x in r["limitations"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description="Analyse match cuts from annotated shots.")
    p.add_argument("input")
    p.add_argument("--settings", help="optional settings JSON merged over the built-in defaults")
    p.add_argument("--profile", default="balanced")
    p.add_argument("--fail-on", choices=sorted(FAIL_LEVELS), help="exit 1 when a boundary reaches this level")
    add_output_arguments(p, default_format="json", include_profile=False)
    a = p.parse_args(argv)
    try:
        s = json.loads(Path(a.input).read_text(encoding="utf-8"))
        cfg = load_settings(a.settings) if a.settings else None
        r = analyze_sequence(s, cfg, a.profile)
        emit_text(render_json(r) if a.format == "json" else render_markdown(r), a.output)
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as e:
        print("error:", e, file=sys.stderr)
        return 2
    if a.fail_on and any(c["verdict"] in FAIL_LEVELS[a.fail_on] for c in r["candidates"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
