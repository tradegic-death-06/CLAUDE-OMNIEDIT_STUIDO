"""Command-line skill retrieval for the Creative Brain."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .retrieval import search_skills


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Editorial task or technique to search for")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Repository root containing skill-catalog.json")
    parser.add_argument("--top-k", type=int, default=5, help="Maximum number of skill matches")
    parser.add_argument("--output", type=Path, help="Optional JSON output path")
    args = parser.parse_args(argv)
    try:
        results = search_skills(args.query, root=args.root, top_k=args.top_k)
    except (ValueError, OSError) as exc:
        print(f"omniedit-skills: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps({"query": args.query, "results": results}, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
        except OSError as exc:
            print(f"omniedit-skills: cannot write output: {exc}", file=sys.stderr)
            return 2
    else:
        print(rendered, end="")
    return 0 if results else 1


if __name__ == "__main__":
    raise SystemExit(main())
