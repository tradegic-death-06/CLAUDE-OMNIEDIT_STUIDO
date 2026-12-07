"""Command-line entry point for the OMNIEDIT media package."""
from __future__ import annotations

import argparse
import sys

from .measure_cuts import main as measure_cuts_main


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="omniedit-media")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("measure-cuts", help="measure audio and face evidence around cuts")
    args, remainder = parser.parse_known_args(argv)
    if args.command == "measure-cuts":
        return measure_cuts_main(remainder)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
