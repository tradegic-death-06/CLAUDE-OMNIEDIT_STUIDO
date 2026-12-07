#!/usr/bin/env python3
"""Build a focused quality, similarity, test, and API report for one skill."""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Callable

from lint_skill_quality import (
    PLACEHOLDER_RE,
    REQUIRED_GROUPS,
    SECTION_SPECIFICITY_HEADINGS,
    _heading_matches,
    _package_identifiers,
    _section_specifics,
    lint_documents,
    load_documents,
    section_blocks,
    shingles,
    similarity,
    specificity_blocks,
    tokens,
)
from new_skill import run_skill_tests


PLACEHOLDER_LINE_RE = re.compile(
    PLACEHOLDER_RE.pattern + r"|\bplaceholder\b", re.IGNORECASE
)
INSTALLATION_SECTION_RE = re.compile(
    r"(?ms)^##\s+Python package installation\b.*\Z"
)


def _placeholder_lines(raw: str) -> list[tuple[int, str]]:
    found = []
    for number, line in enumerate(raw.splitlines(), start=1):
        if PLACEHOLDER_LINE_RE.search(line):
            found.append((number, line.strip()))
    return found


def _first_doc_line(node: ast.AST) -> str:
    doc = ast.get_docstring(node, clean=True)
    return doc.splitlines()[0].strip() if doc else "(no docstring)"


def _package_api(skill_dir: Path) -> tuple[list[tuple[str, str]], list[str]]:
    functions: list[tuple[str, str]] = []
    commands: set[str] = set()
    excluded = {"tests", "__pycache__", ".pytest_cache", "build", "dist"}
    for path in sorted(skill_dir.rglob("*.py")):
        if any(part in excluded for part in path.parts):
            continue
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
        except (OSError, UnicodeError, SyntaxError) as exc:
            functions.append((path.relative_to(skill_dir).as_posix(), f"(parse error: {exc})"))
            continue
        module_parts = list(path.relative_to(skill_dir).with_suffix("").parts)
        if module_parts and module_parts[-1] == "__init__":
            module_parts.pop()
        module = ".".join(module_parts)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                qualified = f"{module}.{node.name}" if module else node.name
                functions.append((qualified, _first_doc_line(node)))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr in {"add_parser", "add_argument"} and node.args:
                    first = node.args[0]
                    if isinstance(first, ast.Constant) and isinstance(first.value, str):
                        value = first.value
                        if node.func.attr == "add_parser":
                            commands.add(value)
                        elif value.startswith("--"):
                            commands.add(value)
    pyproject = skill_dir / "pyproject.toml"
    if pyproject.is_file():
        try:
            text = pyproject.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            text = ""
        match = re.search(r"(?ms)^\[project\.scripts\]\s*\n(.*?)(?=^\[|\Z)", text)
        if match:
            for line in match.group(1).splitlines():
                entry = re.match(r"\s*([A-Za-z0-9_.-]+)\s*=", line)
                if entry:
                    commands.add(entry.group(1))
    return sorted(functions), sorted(commands)


def build_review_pack(
    root: Path | str,
    skill_name: str,
    *,
    test_runner: Callable[[Path, Path], tuple[bool, str]] = run_skill_tests,
) -> tuple[str, bool]:
    root_path = Path(root).resolve()
    docs, load_errors = load_documents(root_path)
    target = next((doc for doc in docs if doc.name == skill_name), None)
    if target is None:
        raise ValueError(f"Skill not found in skill-catalog.json: {skill_name}")
    skill_dir = target.path.parent
    identifiers = _package_identifiers(target.path)
    blocks = section_blocks(target.body)

    required = []
    all_headings = re.findall(r"^#{2,3}\s+(.+?)\s*$", target.body, re.MULTILINE)
    intro = target.body.split("\n## ", 1)[0]
    for group, alternatives in REQUIRED_GROUPS.items():
        heading = next(
            (item for item in all_headings if _heading_matches(item, alternatives)), None
        )
        present = heading is not None or (
            group == "purpose" and len(tokens(intro)) >= 25
        )
        required.append((group, present, heading or ("Introduction" if present else "")))

    section_metrics = []
    for heading, content in blocks:
        words = len(tokens(content))
        section_metrics.append((heading, words))
    specifics = []
    for heading, content in specificity_blocks(target.body):
        numeric, package_ids, failures = _section_specifics(content, identifiers)
        specifics.append((heading, numeric, package_ids, failures,
                          numeric + package_ids + failures))

    body = INSTALLATION_SECTION_RE.sub("", target.body)
    target_body = shingles(body, 3)
    target_description = shingles(target.description, 2)
    ranked = []
    for other in docs:
        if other.name == skill_name:
            continue
        other_body = shingles(INSTALLATION_SECTION_RE.sub("", other.body), 3)
        other_description = shingles(other.description, 2)
        body_score = similarity(target_body, other_body)[0]
        description_score = similarity(target_description, other_description)[0]
        ranked.append((max(body_score, description_score), other.name,
                       body_score, description_score))
    ranked.sort(reverse=True)
    ranked = ranked[:3]

    placeholders = _placeholder_lines(target.raw)
    lint_result = lint_documents([target], root_path)
    lint_errors = list(lint_result["errors"])
    tests_passed, test_output = test_runner(skill_dir, root_path)
    functions, commands = _package_api(skill_dir)

    lines = [
        f"# Skill review pack: {skill_name}",
        "",
        "## Required sections",
        "",
        "| Section | Status | Matched heading |",
        "|---|---|---|",
    ]
    for group, present, heading in required:
        lines.append(f"| {group} | {'present' if present else 'MISSING'} | {heading or '—'} |")
    lines += ["", "## Section word counts", "", "| Section | Words |",
              "|---|---:|"]
    lines.extend(f"| {heading} | {count} |" for heading, count in section_metrics)
    lines += [
        "", "## Concrete specifics by section", "",
        "| Section | Numeric thresholds | Package identifiers / techniques | Failure clauses | Total |",
        "|---|---:|---:|---:|---:|",
    ]
    lines.extend(
        f"| {heading} | {numeric} | {package_ids} | {failures} | {total} |"
        for heading, numeric, package_ids, failures, total in specifics
    )
    lines += ["", "## Placeholder text", ""]
    if placeholders:
        lines.extend(f"- Line {number}: {text}" for number, text in placeholders)
    else:
        lines.append("No placeholder markers found.")
    lines += ["", "## Quality lint", "",
              f"**{'PASS' if not lint_errors else 'FAIL'}**"]
    lines.extend(f"- {error}" for error in lint_errors)
    lines += ["", "## Three most similar skills", "",
              "| Skill | Combined score | Body score | Description score |",
              "|---|---:|---:|---:|"]
    if ranked:
        lines.extend(
            f"| {name} | {score:.4f} | {body_score:.4f} | {description_score:.4f} |"
            for score, name, body_score, description_score in ranked
        )
    else:
        lines.append("| (no other skills) | 0.0000 | 0.0000 | 0.0000 |")
    lines += [
        "", "## Skill test command", "",
        f"`python -m pytest -q {skill_dir.relative_to(root_path) / 'tests'}` "
        "(180-second timeout)",
        f"**{'PASS' if tests_passed else 'FAIL'}**",
        "",
        "```text",
        test_output or "(no test output)",
        "```",
        "", "## Public Python functions", "",
    ]
    if functions:
        lines.extend(f"- `{name}` — {doc}" for name, doc in functions)
    else:
        lines.append("No public functions found.")
    lines += ["", "## CLI commands and options", ""]
    lines.extend(f"- `{command}`" for command in commands)
    if not commands:
        lines.append("No argparse commands/options or project script entry points found.")
    overall = not placeholders and not lint_errors and tests_passed
    lines += ["", f"## Overall result: {'PASS' if overall else 'FAIL'}", ""]
    return "\n".join(lines), overall


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_name")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    try:
        report, passed = build_review_pack(args.root, args.skill_name)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"skill review pack failed: {exc}", file=sys.stderr)
        return 2
    print(report)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
