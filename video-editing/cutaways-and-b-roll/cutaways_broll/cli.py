"""Command-line interface for cutaways and B-roll analysis."""
import argparse, json, sys
from pathlib import Path
from .engine import analyze_project
from .models import EditorialError
from .report_engine import to_json, to_markdown

def main(argv=None) -> int:
    parser=argparse.ArgumentParser(description="Plan cutaways and B-roll from editorial metadata.")
    parser.add_argument("input",help="Project JSON input")
    parser.add_argument("--format",choices=("json","markdown"),default="json")
    parser.add_argument("--output",help="Output file; defaults to stdout")
    parser.add_argument("--profile-dir",help="Optional directory containing profile JSON files")
    args=parser.parse_args(argv)
    try:
        payload=json.loads(Path(args.input).read_text(encoding="utf-8"))
        report=analyze_project(payload,args.profile_dir)
        rendered=to_json(report) if args.format=="json" else to_markdown(report)
        if args.output: Path(args.output).write_text(rendered,encoding="utf-8")
        else: sys.stdout.write(rendered)
        return 0
    except (OSError,json.JSONDecodeError,EditorialError) as exc:
        sys.stderr.write(f"error: {exc}\n"); return 2

if __name__=="__main__": raise SystemExit(main())
