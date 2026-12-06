"""Generate/check the render README capability table from renderer code."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from omniedit_render.planner import feature_matrix_markdown

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "render" / "README.md"
START = "<!-- FEATURE_MATRIX_START -->"
END = "<!-- FEATURE_MATRIX_END -->"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    content = README.read_text(encoding="utf-8")
    before, marker, remainder = content.partition(START)
    if not marker:
        print("README feature matrix start marker missing", file=sys.stderr)
        return 1
    _, end_marker, after = remainder.partition(END)
    if not end_marker:
        print("README feature matrix end marker missing", file=sys.stderr)
        return 1
    generated = "\n" + feature_matrix_markdown() + "\n"
    updated = before + START + generated + END + after
    if args.check:
        if content != updated:
            print("render/README.md feature matrix is stale", file=sys.stderr)
            return 1
        return 0
    README.write_text(updated, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
