from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from .engine import analyze
from omniedit_common.reporting import render_json

def main(argv=None):
    parser = argparse.ArgumentParser(description="Analyse metadata-driven cutting-on-action candidates")
    parser.add_argument("input", type=Path)
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        result = analyze(data)
        if args.format == "json":
            rendered = render_json(result)
        else:
            lines = [f"# Cutting on Action Report: {result['project_id']}", "",
                f"- Frame rate: {result['frame_rate']} fps",
                f"- Editorial intent: {result['editorial_intent']}",
                "- Method: metadata-driven; no video decoding", ""]
            for transition in result["transitions"]:
                lines += [f"## {transition['transition']}",
                          f"Candidates: {transition['candidate_count']}", ""]
                for candidate in transition["candidates"]:
                    lines += [f"### Rank {candidate['rank']} — score {candidate['continuity_score']}/100",
                        f"- Outgoing: frame {candidate['outgoing']['frame']} ({candidate['phase_out']})",
                        f"- Incoming: frame {candidate['incoming']['frame']} ({candidate['phase_in']})",
                        f"- Incoming frame offset: {candidate['incoming_frame_offset']}"]
                    lines += [f"- Diagnostic: {d}" for d in candidate["diagnostics"]] or [
                        "- No continuity warnings from supplied metadata."]
                    lines.append("")
            rendered = "\n".join(lines) + "\n"
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered)
        return 0
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
