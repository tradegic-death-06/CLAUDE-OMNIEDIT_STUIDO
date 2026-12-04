# Cutaways and B-Roll

A metadata-driven editorial planning toolkit for selecting supporting footage, identifying coverage gaps, recommending cutaway placements and flagging potentially misleading visual associations.

## What it does

- Scores B-roll candidates against A-roll topics and visual needs.
- Distinguishes explanatory, contextual, action, detail, cutaway and atmospheric purposes.
- Recommends timeline placement windows and source holds.
- Checks metadata-level location, time-of-day and screen-direction compatibility.
- Detects missing coverage and repeated descriptive metadata.
- Flags unverified, illustrative and reconstructed footage for editorial review.
- Exports machine-readable JSON or an editor-facing Markdown report.

## Quick start

Requires Python 3.10 or newer. Runtime dependencies are standard-library only.

```bash
python -m pip install -e .
python -m cutaways_broll.cli examples/coffee_production.json --format json --output report.json
python -m cutaways_broll.cli examples/coffee_production.json --format markdown --output report.md
```

Or call the API:

```python
import json
from pathlib import Path
from cutaways_broll import analyze_project

project = json.loads(Path("examples/coffee_production.json").read_text())
report = analyze_project(project)
print(json.dumps(report, indent=2))
```

## Editorial profiles

`default`, `documentary`, `interview`, `cinematic`, `commercial` and `fast_paced` profiles configure scoring weights, candidate thresholds and shot-hold ranges. See `profiles/` for the editable JSON configuration.

## Input and output

- Input example: `examples/coffee_production.json`
- Input schema: `schemas/project.schema.json`
- Report schema: `schemas/report.schema.json`
- Detailed contract: `docs/input-output.md`
- Scoring and limitations: `docs/methodology.md`

## Important limitations

This release analyzes supplied metadata, not video media. It does not inspect frames, decode video, transcribe dialogue, perform computer vision or independently verify factual context. The `verified_context` value is an operator-provided assertion. Recommendations are editorial decision support, not automatic edits or guaranteed factual validation.

## Tests

```bash
python -m pip install -e ".[test]"
python -m pytest -q
```

## License

MIT. See the repository-level license if one is supplied; this skill folder does not introduce a separate license file.

## Python package

Distribution: `cutaways-and-b-roll`; import package: `cutaways_broll`. Install the shared foundation from the repository before installing this skill:

```bash
python -m pip install -e ../../common
python -m pip install -e .
```
