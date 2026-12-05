#!/usr/bin/env python3
"""Discover changed skills and emit a GitHub Actions matrix capped at 200 jobs."""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "skill-catalog.json"
MAX_BATCHES = 200


def changed_files(event: str) -> set[str] | None:
    if event in {"schedule", "workflow_dispatch"}:
        return None
    base = os.environ.get("GITHUB_BASE_REF")
    if event == "pull_request" and base:
        command = ["git", "diff", "--name-only", f"origin/{base}...HEAD"]
    elif event == "push":
        event_path = os.environ.get("GITHUB_EVENT_PATH")
        before = None
        if event_path:
            try:
                before = json.loads(Path(event_path).read_text(encoding="utf-8")).get("before")
            except (OSError, json.JSONDecodeError, AttributeError):
                before = None
        if before and set(before) != {"0"}:
            command = ["git", "diff", "--name-only", before, "HEAD"]
        else:
            command = ["git", "diff", "--name-only", "HEAD^", "HEAD"]
    else:
        command = ["git", "diff", "--name-only", "HEAD^", "HEAD"]
    try:
        result = subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}


def select_skills(catalog: list[dict], event: str) -> list[str]:
    all_paths = sorted(item["path"] for item in catalog)
    changed = changed_files(event)
    if changed is None:
        return all_paths
    if not changed:
        return []
    if any(path.startswith(("common/", "tools/", ".github/")) or path in {
        "skill-catalog.json", "requirements-dev.txt"
    } for path in changed):
        return all_paths
    selected = [skill for skill in all_paths if any(
        path == skill or path.startswith(skill + "/") for path in changed
    )]
    return selected


def build_batches(skills: list[str], max_batches: int = MAX_BATCHES) -> list[dict[str, list[str]]]:
    if max_batches < 1:
        raise ValueError("max_batches must be at least 1")
    if not skills:
        return [{"skills": []}]
    batch_size = max(1, math.ceil(len(skills) / max_batches))
    return [{"skills": skills[index:index + batch_size]} for index in range(0, len(skills), batch_size)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--github-output", type=Path, help="Append the matrix output to GITHUB_OUTPUT")
    parser.add_argument("--all", action="store_true", help="Test every catalogued skill")
    args = parser.parse_args()
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("skills"), list):
        raise SystemExit("skill-catalog.json must contain a skills array")
    event = "workflow_dispatch" if args.all else os.environ.get("GITHUB_EVENT_NAME", "local")
    skills = sorted(item["path"] for item in data["skills"])
    if not args.all:
        skills = select_skills(data["skills"], event)
    matrix = {"batch": build_batches(skills)}
    encoded = json.dumps(matrix, separators=(",", ":"))
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as handle:
            handle.write("matrix=" + encoded + chr(10))
            handle.write("skill_count=" + str(len(skills)) + chr(10))
    print(json.dumps({"skill_count": len(skills), "batch_count": len(matrix["batch"]), "matrix": matrix}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
