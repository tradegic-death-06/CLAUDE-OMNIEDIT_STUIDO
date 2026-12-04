"""Command-line interface for render, split, proxy and verification operations."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import LocalBackend, create_proxy
from .errors import RenderError
from .split import split_lossless
from .verify import verify_output


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    render = sub.add_parser("render")
    render.add_argument("edl", type=Path)
    render.add_argument("--output", required=True, type=Path)
    split = sub.add_parser("split")
    split.add_argument("source", type=Path)
    split.add_argument("--max-size-mb", type=float, default=29.0)
    proxy = sub.add_parser("proxy")
    proxy.add_argument("source", type=Path)
    proxy.add_argument("--output", required=True, type=Path)
    proxy.add_argument("--width", type=int, default=960)
    verify = sub.add_parser("verify")
    verify.add_argument("source", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "render":
            edl = json.loads(args.edl.read_text(encoding="utf-8"))
            report = LocalBackend().execute(edl, args.output)
        elif args.command == "split":
            report = split_lossless(args.source, max_size_bytes=int(args.max_size_mb * 1_000_000))
        elif args.command == "proxy":
            report = create_proxy(args.source, args.output, width=args.width)
        else:
            report = verify_output(args.source)
        print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
        return 0 if report.get("passed", True) else 1
    except (OSError, ValueError, RenderError) as exc:
        print(f"omniedit-render: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
