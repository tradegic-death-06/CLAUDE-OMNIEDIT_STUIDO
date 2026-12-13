from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from .engine import analyze
from omniedit_common.cli import add_output_arguments, emit_text, load_json_object
from omniedit_common.reporting import render_json

def main(argv=None):
    parser = argparse.ArgumentParser(description="Analyse metadata-driven cutting-on-action candidates")
    parser.add_argument("input", type=Path)
    add_output_arguments(parser, default_format="json", include_profile=False)
    args = parser.parse_args(argv)
    try:
        data = load_json_object(args.input)
        result = analyze(data)
        if args.format == "json":
            rendered = render_json(result)
        else:
            lines = [f"# Cutting on Action Report: {result['project_id']}", "",
                f"- Frame rate: {result['frame_rate']} fps",
                f"- Editorial intent: {result['editorial_intent']}",
                "- Transitions: " + ", ".join(f"{t['transition']} {t['status']}" for t in result["transitions"]),
                "- Method: metadata-driven; no video decoding", ""]
            for transition in result["transitions"]:
                lines += [f"## {transition['transition']}",
                          f"Candidates: {transition['candidate_count']} ({transition['status']})", ""]
                for note in transition["unpaired_actions"]:
                    lines.append(f"- Unpaired action `{note['action_id']}` ({note['subject_id']}), only in "
                                 f"{note['only_in']}: {note['reason']}")
                for candidate in transition["candidates"]:
                    lines += [f"### Rank {candidate['rank']} — score {candidate['continuity_score']}/100 "
                              f"({candidate['grade']}, confidence {candidate['confidence']})",
                        f"- Edit: leave {candidate['edit']['cut_out']['shot_id']} at frame {candidate['edit']['cut_out']['frame']}, "
                        f"enter {candidate['edit']['cut_in']['shot_id']} at frame {candidate['edit']['cut_in']['frame']}",
                        f"- Outgoing: frame {candidate['outgoing']['frame']} ({candidate['phase_out']})",
                        f"- Incoming: frame {candidate['incoming']['frame']} ({candidate['phase_in']})",
                        f"- Incoming frame offset: {candidate['incoming_frame_offset']}"]
                    lines += [f"- Diagnostic: {d}" for d in candidate["diagnostics"]] or [
                        "- No continuity warnings from supplied metadata."]
                    lines.append("")
            lines += ["## Limitations"] + [f"- {text}" for text in result["limitations"]]
            rendered = "\n".join(lines) + "\n"
        emit_text(rendered, args.output)
        return 0
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
