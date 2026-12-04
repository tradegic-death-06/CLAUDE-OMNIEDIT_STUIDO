"""Deterministic JSON and Markdown report rendering."""
import json
from dataclasses import asdict, is_dataclass

def _data(report):
    value = report.to_dict() if hasattr(report, "to_dict") else asdict(report) if is_dataclass(report) else report
    if not isinstance(value, dict):
        raise ValueError("Report must serialize to an object")
    return value

def render_json(report, indent=2):
    return json.dumps(_data(report), indent=indent, ensure_ascii=False, sort_keys=True, allow_nan=False) + chr(10)

def render_markdown(report):
    data = _data(report)
    lines = [f"# {data.get('title', 'Analysis report')}", "", "## Findings", ""]
    findings = data.get("findings") or []
    if not findings:
        lines.append("No findings recorded.")
    for item in findings:
        lines.append(f"- **{str(item.get('severity', 'info')).upper()} — {item.get('code', 'NOTE')}:** {item.get('message', '')}")
    scores = data.get("scores") or {}
    if scores:
        lines.extend(["", "## Scores", ""])
        lines.extend(f"- **{key}:** {value if value is not None else 'unknown'}" for key, value in sorted(scores.items()))
    for heading, key in (("Warnings", "warnings"), ("Limitations", "limitations")):
        values = data.get(key) or []
        lines.extend(["", f"## {heading}", ""])
        lines.extend(f"- {value}" for value in values) if values else lines.append("- None recorded.")
    return chr(10).join(lines).rstrip() + chr(10)
