"""Command-line validation for OMNIEDIT EDL documents."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .edl import summarize_edl, validate_edl


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edl", type=Path, help="Path to an EDL JSON document")
    parser.add_argument("--output", type=Path, help="Optional path for the validation report JSON")
    args = parser.parse_args(argv)
    try:
        document = json.loads(args.edl.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"omniedit-edl: cannot read EDL: {exc}", file=sys.stderr)
        return 2

    issues = validate_edl(document)
    report = {"summary": summarize_edl(document), "issues": issues}
    rendered = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if args.output:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
        except OSError as exc:
            print(f"omniedit-edl: cannot write report: {exc}", file=sys.stderr)
            return 2
    else:
        print(rendered, end="")
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
