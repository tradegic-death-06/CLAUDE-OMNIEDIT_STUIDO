"""Compile a structured editorial plan JSON document into validated EDL 1.0."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .planning import EditorialPlanError, compile_plan


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="Path to structured editorial plan JSON")
    parser.add_argument("--output", type=Path, required=True, help="Destination EDL JSON path")
    args = parser.parse_args(argv)
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
        edl = compile_plan(plan)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(edl, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except (OSError, UnicodeError, json.JSONDecodeError, EditorialPlanError) as exc:
        print(f"omniedit-plan: {exc}", file=sys.stderr)
        return 1
    print(f"Valid EDL 1.0 written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
