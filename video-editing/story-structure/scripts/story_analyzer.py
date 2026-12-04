#!/usr/bin/env python3
"""Analyze structured story outlines and produce reviewable reports.

The analyzer performs deterministic completeness and consistency checks.
It does not assign an artistic-quality score or infer emotional meaning.
Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from omniedit_common.reporting import render_json


SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}
REQUIRED_SCENE_FIELDS = ("id", "title", "summary")


def load_story(path: Path) -> Dict[str, Any]:
    """Load a UTF-8 JSON story outline and validate its top-level type."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Input file does not exist: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise ValueError("Story input must be a JSON object.")
    return data


def _finding(code: str, severity: str, message: str, scene_id: Optional[str] = None) -> Dict[str, Any]:
    item = {"code": code, "severity": severity, "message": message}
    if scene_id:
        item["scene_id"] = scene_id
    return item


def _normalise(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def analyze_story(story: Dict[str, Any]) -> Dict[str, Any]:
    """Return a machine-readable structural checklist report."""
    findings: List[Dict[str, Any]] = []
    title = str(story.get("title") or "Untitled story").strip()
    story_format = _normalise(story.get("format") or "unspecified")
    scenes = story.get("scenes", [])

    if not isinstance(scenes, list):
        raise ValueError("'scenes' must be a JSON array.")
    if not scenes:
        findings.append(_finding("SCENES_EMPTY", "error", "No scenes or beats were supplied."))
    if not str(story.get("central_question") or "").strip():
        findings.append(_finding("CENTRAL_QUESTION_MISSING", "warning",
                                 "Add the central story question or state why the project is not question-led."))

    ids: List[str] = []
    summaries: List[str] = []
    total_duration = 0.0
    known_duration_count = 0
    evidence_missing: List[str] = []
    scene_count = len(scenes)

    for index, scene in enumerate(scenes, start=1):
        if not isinstance(scene, dict):
            findings.append(_finding("SCENE_NOT_OBJECT", "error",
                                     f"Scene entry {index} must be a JSON object."))
            continue

        scene_id = str(scene.get("id") or "").strip()
        label = scene_id or f"entry {index}"

        for field in REQUIRED_SCENE_FIELDS:
            if not str(scene.get(field) or "").strip():
                findings.append(_finding("SCENE_FIELD_MISSING", "warning",
                                         f"Scene {label} is missing '{field}'.", scene_id or None))

        if scene_id:
            ids.append(scene_id)
        summary = _normalise(scene.get("summary"))
        if summary:
            summaries.append(summary)

        duration = scene.get("duration_seconds")
        if duration is not None:
            if isinstance(duration, bool) or not isinstance(duration, (int, float)) or duration < 0:
                findings.append(_finding("DURATION_INVALID", "error",
                                         f"Scene {label} has an invalid duration_seconds value.", scene_id or None))
            else:
                total_duration += float(duration)
                known_duration_count += 1

        if story_format in {"documentary", "nonfiction", "non-fiction"}:
            evidence = scene.get("evidence", [])
            if not isinstance(evidence, list) or not evidence:
                evidence_missing.append(label)
                findings.append(_finding("DOCUMENTARY_EVIDENCE_UNREFERENCED", "warning",
                                         f"Documentary scene {label} has no evidence/source reference recorded.",
                                         scene_id or None))

        if index > 1 and not str(scene.get("change") or "").strip():
            findings.append(_finding("SCENE_CHANGE_UNSPECIFIED", "info",
                                     f"Describe what changes or is newly understood in scene {label}.",
                                     scene_id or None))

    duplicate_ids = sorted(key for key, count in Counter(ids).items() if count > 1)
    for duplicate in duplicate_ids:
        findings.append(_finding("SCENE_ID_DUPLICATE", "error",
                                 f"Scene identifier '{duplicate}' is used more than once.", duplicate))

    duplicate_summaries = sorted(key for key, count in Counter(summaries).items() if count > 1)
    for duplicate in duplicate_summaries:
        findings.append(_finding("SCENE_SUMMARY_REPEATED", "warning",
                                 f"A scene summary is repeated: '{duplicate[:90]}'."))
    if scene_count >= 3 and len(summaries) >= 3 and len(set(summaries)) == 1:
        findings.append(_finding("PROGRESSION_MAY_BE_STATIC", "warning",
                                 "All supplied scene summaries are identical; check whether the outline shows progression."))

    if story_format in {"documentary", "nonfiction", "non-fiction"} and evidence_missing:
        findings.append(_finding("DOCUMENTARY_EVIDENCE_REVIEW", "info",
                                 "Confirm that each factual sequence has traceable source context."))

    findings.sort(key=lambda item: (SEVERITY_ORDER.get(item["severity"], 9), item.get("scene_id", ""), item["code"]))
    errors = sum(item["severity"] == "error" for item in findings)
    warnings = sum(item["severity"] == "warning" for item in findings)
    infos = sum(item["severity"] == "info" for item in findings)

    return {
        "report_version": "1.0",
        "title": title,
        "format": story_format,
        "summary": {
            "scene_count": scene_count,
            "scenes_with_duration": known_duration_count,
            "known_duration_seconds": round(total_duration, 3),
            "finding_count": len(findings),
            "errors": errors,
            "warnings": warnings,
            "information": infos,
        },
        "findings": findings,
        "limitations": [
            "This report checks supplied structured notes; it does not inspect source media.",
            "A missing field is a review prompt, not proof that the story element is absent.",
            "No artistic-quality, emotional-impact, or audience-retention score is calculated.",
            "Documentary evidence references are recorded metadata and are not independently verified.",
        ],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    """Render a concise human-readable report without losing finding identifiers."""
    summary = report["summary"]
    lines = [
        f"# Story Structure Report: {report['title']}",
        "",
        f"- **Format:** {report['format']}",
        f"- **Scenes / beats:** {summary['scene_count']}",
        f"- **Known combined duration:** {summary['known_duration_seconds']:.3f} seconds",
        f"- **Findings:** {summary['finding_count']} "
        f"({summary['errors']} errors, {summary['warnings']} warnings, {summary['information']} info)",
        "",
        "## Findings",
        "",
    ]
    if not report["findings"]:
        lines.append("No automated checklist findings. This is not a certification of story quality.")
    else:
        for item in report["findings"]:
            scene = f" [{item['scene_id']}]" if item.get("scene_id") else ""
            lines.append(f"- **{item['severity'].upper()} — {item['code']}**{scene}: {item['message']}")
    lines.extend(["", "## Limitations", ""])
    lines.extend(f"- {item}" for item in report["limitations"])
    lines.append("")
    return "\n".join(lines)


def write_report(report: Dict[str, Any], output: Optional[Path], output_format: str) -> str:
    """Serialize report; write to a path when supplied, otherwise return text."""
    rendered = (json.dumps(report, ensure_ascii=False, indent=2) + "\n"
                if output_format == "json" else render_markdown(report))
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    return rendered


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run structural checks on a JSON story outline.")
    parser.add_argument("input", type=Path, help="Path to a story-outline JSON file.")
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown",
                        help="Report format (default: markdown).")
    parser.add_argument("--output", type=Path, help="Optional output file; stdout is used when omitted.")
    return parser


def main(argv: Optional[Iterable[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        story = load_story(args.input)
        report = analyze_story(story)
        rendered = write_report(report, args.output, args.format)
        if not args.output:
            sys.stdout.write(rendered)
        return 1 if report["summary"]["errors"] else 0
    except (ValueError, OSError) as exc:
        print(f"story-analyzer: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
