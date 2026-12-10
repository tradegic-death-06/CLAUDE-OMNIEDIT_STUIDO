"""Command line: omniedit-perceive."""
from __future__ import annotations

import argparse
import json
import sys

from .engine import perceive
from .errors import MediaError


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="omniedit-perceive",
                                description="Turn a video into pictures and measurements an AI reviewer can read.")
    p.add_argument("input", help="video or audio file")
    p.add_argument("-o", "--output", required=True, help="empty or new output folder")
    p.add_argument("--every", type=float, default=2.0, help="seconds between frames (default 2)")
    p.add_argument("--max-frames", type=int, default=72, help="frame limit; the interval widens to fit (default 72)")
    p.add_argument("--at", help="comma-separated seconds to capture instead of an interval")
    p.add_argument("--start", type=float, default=0.0, help="first second to sample")
    p.add_argument("--end", type=float, help="last second to sample")
    p.add_argument("--cols", type=int, default=4)
    p.add_argument("--rows", type=int, default=3)
    p.add_argument("--width", type=int, default=400, help="width of one frame cell in pixels")
    p.add_argument("--scenes", action="store_true", help="add a frame just after each detected scene change")
    p.add_argument("--transcript", help="SRT or WebVTT file to attach to the timeline")
    p.add_argument("--no-frames", action="store_true")
    p.add_argument("--no-audio", action="store_true")
    p.add_argument("--overwrite", action="store_true", help="replace an earlier bundle in the output folder")
    return p


def main(argv: list[str] | None = None) -> int:
    """Exit 0 on success, 2 for invalid input or a failed media step."""
    args = _parser().parse_args(argv)
    try:
        explicit = [float(x) for x in args.at.split(",") if x.strip()] if args.at else None
        report = perceive(args.input, args.output, every=args.every, max_frames=args.max_frames, cols=args.cols,
                          rows=args.rows, width=args.width, explicit_times=explicit, start=args.start,
                          end=args.end, use_scenes=args.scenes, transcript_path=args.transcript,
                          include_frames=not args.no_frames, include_audio=not args.no_audio,
                          overwrite=args.overwrite)
    except (MediaError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    summary = {"output": args.output, "guide": "PERCEPTION.md", "report": "perception.json",
               "sheets": [s["file"] for s in report.get("frames", {}).get("sheets", [])],
               "audio": bool(report.get("audio")), "warnings": report["warnings"]}
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
