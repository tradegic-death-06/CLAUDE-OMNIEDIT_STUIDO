"""Read-only media inventory, technical validation, project audit and reporting.

Run installed (`core-editing ...`, `python -m core_editing.core_editing ...`) or directly
(`python scripts/core_editing.py ...`). Source media and project files are never modified.
Exit codes: 0 ok, 1 when --fail-on triggers, 2 for invalid input or a failed operation.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):  # direct script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from scripts.audit import audit  # noqa: E402
    from scripts.checks import check_consistency, check_file, validate  # noqa: E402,F401
    from scripts.findings import Finding  # noqa: E402,F401
    from scripts.probe import probe, summarise  # noqa: E402,F401
    from scripts.profiles import ProfileError, load_preset, load_profile  # noqa: E402
    from scripts.report import make_report, write_json, write_markdown  # noqa: E402
    from scripts.scan import inventory  # noqa: E402
else:
    from .audit import audit
    from .checks import check_consistency, check_file, validate  # noqa: F401
    from .findings import Finding  # noqa: F401
    from .probe import probe, summarise  # noqa: F401
    from .profiles import ProfileError, load_preset, load_profile
    from .report import make_report, write_json, write_markdown
    from .scan import inventory

__all__ = ["audit", "inventory", "validate", "make_report", "write_json", "write_markdown", "probe", "summarise", "main"]


def _profile(args) -> dict:
    if getattr(args, "preset", None):
        return load_preset(args.preset)
    return load_profile(getattr(args, "profile", None))


def _fail(report: dict, level: str) -> bool:
    s = report["summary"]
    return (level == "error" and s["errors"] > 0) or (level == "warning" and (s["errors"] or s["warnings"]) > 0)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="core-editing", description="Read-only media inventory, validation, audit and reports.")
    sub = parser.add_subparsers(dest="op", required=True)
    for name in ("inventory", "validate", "audit", "report"):
        p = sub.add_parser(name)
        p.add_argument("input", type=Path)
        p.add_argument("--follow-symlinks", action="store_true", help="Include symlinked files and folders (skipped by default)")
        if name != "audit":
            g = p.add_mutually_exclusive_group()
            g.add_argument("--profile", type=Path, help="Profile JSON file")
            g.add_argument("--preset", help="Built-in preset: general-review, web-1080p, vertical-1080x1920")
            p.add_argument("--ffprobe", default="ffprobe")
            p.add_argument("--timeout", type=float, default=30)
            p.add_argument("--jobs", type=int, default=4, help="Parallel probes, 1-16 (default 4)")
            p.add_argument("--no-probe", action="store_true")
        if name == "inventory":
            p.add_argument("--top-level-only", action="store_true")
        else:
            p.add_argument("--fail-on", choices=("none", "error", "warning"), default="none")
        if name == "report":
            p.add_argument("--output-dir", type=Path, default=Path("core-editing-report"))
        else:
            p.add_argument("--output", type=Path, default=Path(f"{name}.json"))
    args = parser.parse_args(argv)
    try:
        report = None
        if args.op == "audit":
            result = audit(args.input, args.follow_symlinks)
            report = make_report(project_audit=result)
            write_json(result, args.output)
        elif args.op == "inventory":
            result = inventory(args.input, not args.no_probe, not args.top_level_only, args.ffprobe, args.timeout,
                               args.jobs, args.follow_symlinks)
            write_json(result, args.output)
        else:
            profile = _profile(args)
            data = inventory(args.input, not args.no_probe, True, args.ffprobe, args.timeout, args.jobs, args.follow_symlinks)
            findings = validate(data, profile)
            if args.op == "validate":
                report = make_report(data, findings, profile=profile)
                write_json(report, args.output)
            else:
                report = make_report(data, findings, audit(args.input, args.follow_symlinks), profile)
                write_json(report, args.output_dir / "report.json")
                write_markdown(report, args.output_dir / "report.md")
        print(json.dumps({"operation": args.op, "completed": True,
                          **({"errors": report["summary"]["errors"], "warnings": report["summary"]["warnings"]} if report else {})}))
        if report and getattr(args, "fail_on", "none") != "none" and _fail(report, args.fail_on):
            return 1
        return 0
    except (ValueError, RuntimeError, OSError, ProfileError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
