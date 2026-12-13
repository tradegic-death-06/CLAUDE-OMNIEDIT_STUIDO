# Cutting on Action

A dependency-free Python tool for evaluating **metadata-described action continuity** between adjacent video shots. It ranks candidate edit points and explains likely continuity problems using frame-level observations supplied by an editor or an upstream tracking system.

## Features
- Match action observations across adjacent shots using shared action and subject identifiers.
- Compare action phase, subject position, screen direction (angle between motion vectors), relative speed, picture room around the cut, the phase the cut falls in and the framing change.
- Rank candidate cut points with an explicit weighted score, a grade (strong, workable, weak) and a confidence that reflects missing measurements.
- State the exact cut-out and cut-in frames and list actions that have no partner in the next shot.
- Report shot-local frame offsets, transition status and continuity diagnostics.
- Export JSON or Markdown reports from the command line.

## Scope and limitations
This package does **not** ingest, decode or visually understand video. It does not estimate poses or track objects. Those measurements must be supplied as metadata by an editor or another analysis pipeline. Scores are heuristic rankings, not guarantees; review every candidate in the actual footage. Sound continuity is not measured.

## Requirements and installation
Python 3.10 or newer. Runtime dependencies: none.

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows: .venv\Scripts\activate
python -m pip install .
```

For development: `python -m pip install -r requirements.txt`, then `python -m pytest -q`.

## Input
See `examples/matched_action.json` and `schemas/action_input.schema.json`. Each shot supplies a positive `duration_frames` and action events. Frame indices are zero-based. Optional position and motion vectors use two numbers; keep coordinate and velocity scales consistent across shots.

Supported phases: preparation, initiation, movement, contact, follow_through, recovery, completion.

## Usage
```bash
cutting-on-action examples/matched_action.json --format json --output report.json
cutting-on-action examples/matched_action.json --format markdown --output report.md
# Without installation:
python -m cutting_on_action.cli examples/matched_action.json --format json
```

`incoming_frame_offset` is incoming event frame minus outgoing event frame in shot-local coordinates. It is not an instruction to slip an entire clip by that amount.

## Editorial intent
Set `analysis_options.editorial_intent` to `seamless_continuity`, `accelerated_action` or `dramatic_emphasis`. These adjust ranking emphasis, not source measurements. Starter profiles are in `profiles/`.

## Contributing
Include a minimal input JSON, expected behavior and actual output with bug reports. Run the tests before submitting changes and cover scoring changes with regression tests.

## License
No license has been declared. All rights are reserved unless the repository owner adds an explicit license; do not assume this project is open-source licensed.

## Python package

Distribution: `cutting-on-action`; import package: `cutting_on_action`. Install the shared foundation from the repository before installing this skill:

```bash
python -m pip install -e ../../common
python -m pip install -e .
```
