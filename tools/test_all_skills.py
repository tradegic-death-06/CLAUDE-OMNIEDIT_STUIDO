#!/usr/bin/env python3
"""Run each skill's pytest suite from its own package directory."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "video-editing"


def main() -> int:
    skills = sorted(path.parent for path in SKILL_ROOT.glob("*/SKILL.md"))
    if not skills:
        print("No skill packages were discovered under video-editing/", file=sys.stderr)
        return 2

    results: list[tuple[str, int]] = []
    for skill in skills:
        test_dir = skill / "tests"
        if not test_dir.is_dir():
            print(f"FAIL {skill.relative_to(ROOT)}: tests/ directory is missing", file=sys.stderr)
            results.append((skill.name, 2))
            continue

        print(f"\n===== {skill.relative_to(ROOT)} =====", flush=True)
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
            cwd=skill,
            env=env,
            check=False,
        )
        results.append((skill.name, result.returncode))

    print("\n===== SKILL TEST SUMMARY =====")
    for name, code in results:
        print(f"{'PASS' if code == 0 else 'FAIL'}  {name}")

    failed = [name for name, code in results if code != 0]
    if failed:
        print(f"\n{len(failed)} of {len(results)} skill suites failed: {', '.join(failed)}", file=sys.stderr)
        return 1

    print(f"\nAll {len(results)} skill test suites passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
