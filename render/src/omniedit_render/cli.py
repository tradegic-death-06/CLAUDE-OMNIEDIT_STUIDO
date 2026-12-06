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
from .evidence import create_evidence_report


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
    evidence = sub.add_parser("evidence", help="write JSON/Markdown verification and a frame contact sheet")
    evidence.add_argument("source", type=Path)
    evidence.add_argument("--output-dir", type=Path)
    evidence.add_argument("--samples", type=int, default=16)
    evidence.add_argument("--columns", type=int, default=4)
    evidence.add_argument("--contact-sheet-width", type=int, default=320)
    args = parser.parse_args(argv)
    try:
        if args.command == "render":
            edl = json.loads(args.edl.read_text(encoding="utf-8"))
            report = LocalBackend().execute(edl, args.output)
        elif args.command == "split":
            report = split_lossless(args.source, max_size_bytes=int(args.max_size_mb * 1_000_000))
        elif args.command == "proxy":
            report = create_proxy(args.source, args.output, width=args.width)
        elif args.command == "evidence":
            report = create_evidence_report(
                args.source, output_dir=args.output_dir, samples=args.samples,
                columns=args.columns, contact_sheet_width=args.contact_sheet_width,
            )
        else:
            report = verify_output(args.source)
        print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
        return 0 if report.get("passed", True) else 1
    except (OSError, ValueError, RenderError) as exc:
        print(f"omniedit-render: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
