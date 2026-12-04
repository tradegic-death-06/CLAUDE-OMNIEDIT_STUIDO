#!/usr/bin/env python3
"""Run shared foundation, tooling, Creative Brain and catalog-selected skill suites concurrently."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_suite(label: str, cwd: Path, path: str) -> tuple[str, int, str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    import_paths = [str(ROOT / "common" / "src"), str(ROOT / "brain" / "src")]
    env["PYTHONPATH"] = os.pathsep.join(import_paths + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", path],
        cwd=cwd, env=env, capture_output=True, text=True,
    )
    return label, result.returncode, result.stdout + result.stderr


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1),
                        help="Maximum concurrent test processes (default: up to 8)")
    parser.add_argument("--skills", nargs="+",
                        help="Optional catalog skill paths or slugs; defaults to every catalogued skill")
    parser.add_argument("--skip-shared", action="store_true",
                        help="Skip the tools, common, media and Creative Brain suites (for an already validated CI matrix)")
    parser.add_argument("--skip-scaffold", action="store_true",
                        help="Skip the temporary scaffold acceptance check")
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error("--workers must be at least 1")

    catalog = json.loads((ROOT / "skill-catalog.json").read_text(encoding="utf-8"))
    entries = catalog.get("skills", [])
    by_path = {item["path"]: item for item in entries}
    by_name = {item["name"]: item for item in entries}
    if args.skills:
        selected = []
        for requested in args.skills:
            item = by_path.get(requested) or by_name.get(requested)
            if item is None:
                parser.error(f"Unknown catalogued skill: {requested}")
            selected.append(item)
        if len({item["path"] for item in selected}) != len(selected):
            parser.error("--skills contains duplicate skill paths")
    else:
        selected = sorted(entries, key=lambda item: item["path"])
    if not selected:
        print("No catalogued skills selected.", file=sys.stderr)
        return 2

    if not args.skip_scaffold:
        scaffold = subprocess.run([sys.executable, str(ROOT / "tools" / "test_scaffold.py")],
                                  cwd=ROOT, capture_output=True, text=True)
        print(scaffold.stdout, end="")
        if scaffold.stderr:
            print(scaffold.stderr, end="", file=sys.stderr)
        if scaffold.returncode:
            print("Scaffold validation failed; test suites were not started.", file=sys.stderr)
            return scaffold.returncode

    tasks = []
    if not args.skip_shared:
        tasks.extend([
            ("tools", ROOT, "tools/test_discover_skills.py"),
            ("common", ROOT, "common/tests"),
            ("media", ROOT, "media/tests"),
            ("brain", ROOT, "brain/tests"),
        ])
    tasks.extend(
        (item["path"], ROOT / item["path"], "tests")
        for item in selected
    )
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(lambda item: run_suite(*item), tasks))

    print("\n===== TEST RESULTS =====")
    for label, code, output in results:
        print(f"\n===== {label} =====")
        if output.strip():
            print(output.rstrip())
        print(f"{'PASS' if code == 0 else 'FAIL'} {label}")
    failed = [label for label, code, _ in results if code]
    if failed:
        print("\nFailed: " + ", ".join(failed), file=sys.stderr)
        return 1
    print(f"\nAll {len(results)} test suites passed using up to {args.workers} workers.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
