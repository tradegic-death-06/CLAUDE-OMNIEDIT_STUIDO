"""Report assembly and writers."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from omniedit_common.reporting import render_json

from .findings import Finding
from .scan import now_unix

BOUNDARY = "Metadata and folder checks cannot judge story, performance, emotion, continuity meaning or editorial intent."


def make_report(data=None, findings=None, project_audit=None, profile=None) -> dict[str, Any]:
    findings = list(findings or [])
    rows = [f.as_dict() if isinstance(f, Finding) else f for f in findings]
    if project_audit:
        seen = {(r["code"], r["path"]) for r in rows}
        rows += [r for r in project_audit.get("findings", []) if (r["code"], r["path"]) not in seen]
    return {"report_type": "core_editing_report", "schema_version": "2.0", "generated_unix": now_unix(),
            "profile": profile, "inventory": data, "project_audit": project_audit, "findings": rows,
            "summary": {"errors": sum(r["severity"] == "error" for r in rows),
                        "warnings": sum(r["severity"] == "warning" for r in rows),
                        "info": sum(r["severity"] == "info" for r in rows)},
            "interpretation_boundary": BOUNDARY}


def write_json(data: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_json(data), encoding="utf-8")


def write_markdown(data: dict[str, Any], path: Path) -> None:
    s = data.get("summary", {})
    lines = ["# Core Editing Technical Report", "", f"- Errors: {s.get('errors', 0)}", f"- Warnings: {s.get('warnings', 0)}",
             f"- Info: {s.get('info', 0)}", ""]
    inv = data.get("inventory")
    if inv:
        t = inv["totals"]
        lines += ["## Inventory", "", f"- Files: {t['files']} (video {t['video']}, audio {t['audio']}, image {t['image']}), {t['bytes']} bytes",
                  f"- Skipped: {inv['skipped']['hidden_or_system']} hidden/system, {inv['skipped']['symlinks']} symlinks"]
        for seq in inv.get("image_sequences", []):
            lines.append(f"- Sequence `{seq['pattern']}` {seq['first']}-{seq['last']}, {seq['frames']} frames, {seq['missing_count']} missing")
        lines.append("")
    lines += ["## Findings", ""]
    for f in data.get("findings", []):
        lines += [f"### [{f['severity'].upper()}] {f['code']}", f"- Path: `{f['path']}`", f"- {f['message']}",
                  f"- Evidence: `{json.dumps(f.get('evidence', {}), ensure_ascii=False)}`", ""]
    if not data.get("findings"):
        lines.append("No findings recorded.")
    lines += ["", "## Interpretation boundary", "", data.get("interpretation_boundary", "")]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
