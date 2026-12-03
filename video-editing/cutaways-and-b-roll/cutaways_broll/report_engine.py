"""Stable JSON and Markdown report rendering."""
import json

def to_json(report: dict, indent: int = 2) -> str:
    return json.dumps(report, indent=indent, ensure_ascii=False, sort_keys=True) + "\n"

def to_markdown(report: dict) -> str:
    lines=[f"# Editorial report: {report['project']['title']}","",f"Profile: `{report['project']['profile']}`","", "## Recommendations", ""]
    if not report["recommendations"]: lines.append("No candidate recommendations were produced.")
    for r in report["recommendations"]:
        lines += [f"### {r['asset_id']} → {r['a_roll_segment']}",f"- Purpose: `{r['editorial_purpose']}`",f"- Score: **{r['score']}/100**",f"- Placement: {r['placement_start']}–{r['placement_end']} s",f"- Reason: {r['reason']}"]
        if r["warnings"]: lines.append("- Warnings: " + "; ".join(r["warnings"]))
        lines.append("")
    lines += ["## Coverage gaps",""]
    lines += [f"- {g['segment_id']}: {g['reason']} (need: {g['suggested_shot_need']})" for g in report["coverage_gaps"]] or ["- None detected against the configured score threshold."]
    lines += ["", "## Editorial warnings", ""]
    lines += [f"- {w}" for w in report["editorial_warnings"]] or ["- None."]
    lines += ["","> This report evaluates supplied metadata only. It does not inspect video or independently verify factual claims.",""]
    return "\n".join(lines)
