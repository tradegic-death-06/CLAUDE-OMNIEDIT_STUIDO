"""Command line: exit 0 ok, 1 when --fail-on triggers, 2 for invalid input."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import analyze_project
from .errors import EditorialError
from .profiles import load_profiles
from .report_engine import to_json, to_markdown


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="cutaways-broll", description="Plan cutaways and B-roll from editorial metadata.")
    ap.add_argument("input", help="Project JSON")
    ap.add_argument("--format", choices=("json", "markdown"), default="json")
    ap.add_argument("--output", help="Output file (default: stdout)")
    ap.add_argument("--profiles", help="JSON file whose profiles replace the built-in ones")
    ap.add_argument("--fail-on", choices=("none", "error", "warning"), default="none",
                    help="Exit 1 when a finding of this severity (or worse) exists")
    args = ap.parse_args(argv)
    try:
        payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
        report = analyze_project(payload, load_profiles(args.profiles) if args.profiles else None)
        rendered = to_json(report) if args.format == "json" else to_markdown(report)
        if args.output:
            Path(args.output).write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered)
    except (OSError, json.JSONDecodeError, EditorialError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    sev = {f["severity"] for f in report["findings"]}
    if args.fail_on == "error" and "error" in sev:
        return 1
    if args.fail_on == "warning" and sev & {"error", "warning"}:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
