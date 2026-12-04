"""Reusable CLI input/output conventions."""
import argparse
import json
import sys
from pathlib import Path

def add_output_arguments(parser, default_format="json", include_profile=True):
    """Add the common report output flags without overriding skill-specific options."""
    parser.add_argument("--format", choices=("json", "markdown"), default=default_format)
    parser.add_argument("--output", type=Path, help="Output file; stdout when omitted")
    if include_profile:
        parser.add_argument("--profile", type=Path, help="Optional JSON profile")

def load_json_object(path):
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Input file does not exist: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    if not isinstance(value, dict):
        raise ValueError("JSON root must be an object")
    return value

def emit_text(text, output=None):
    text = text if text.endswith(chr(10)) else text + chr(10)
    if output is None:
        sys.stdout.write(text)
        return
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8")
