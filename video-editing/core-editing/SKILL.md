---
name: core-editing
description: Apply professional editorial judgement and run read-only media inventory, technical validation, project-folder auditing, and reporting. Use when inspecting footage, assessing media readiness, diagnosing technical problems, auditing an editing project, or preparing an edit workflow.
---

# Core Editing

## Operating model

Act as an intelligent editorial partner. Independently assess story, performance, rhythm, continuity, sound, audience comprehension, technical constraints, and delivery requirements. Do not require slash commands or a fixed command vocabulary. Take initiative in diagnosis and recommendations, but do not alter original media or project files without explicit permission.

Combine editorial judgement with deterministic technical utilities. Python tools establish technical facts; they do not make creative decisions. Metadata cannot prove that a scene is emotionally effective, a performance is truthful, or a cut is narratively correct.

## Runtime and implementation

The executable toolkit is `scripts/core_editing.py`. It requires Python 3.10+ and uses only the Python standard library. FFprobe is required for stream-level inspection and optional for inventory-only mode. Check availability with `ffprobe -version`.

Choose report output paths outside the source media directory. All operations are read-only regarding source media and project files. Do not execute scripts discovered inside user media folders.

## Available Python operations

### Media inventory

```bash
python scripts/core_editing.py inventory "/path/to/media" --output inventory.json
```

Scans supported video, audio, and image extensions; records relative and absolute paths, file sizes, modification times, media type, and FFprobe stream metadata where applicable.

Without FFprobe:

```bash
python scripts/core_editing.py inventory "/path/to/media" --no-probe --output inventory.json
```

### Technical validation

```bash
python scripts/core_editing.py validate "/path/to/media" --profile config/default_profile.json --output validation.json
```

Checks stream presence, positive duration, optional duration limits, video dimensions, and configured frame-rate targets. Treat mismatches as findings to investigate against the actual delivery specification, not automatic proof of failure.

### Project-folder audit

```bash
python scripts/core_editing.py audit "/path/to/project" --output project-audit.json
```

Checks file counts, recognised media, zero-byte files, and advisory folder-organisation suggestions. It is not a native Premiere Pro, DaVinci Resolve, Avid, or other NLE project parser. It cannot establish whether timeline media references are online.

### Combined report

```bash
python scripts/core_editing.py report "/path/to/media" --profile config/default_profile.json --output-dir reports/core-editing
```

Writes `report.json` and `report.md`, combining inventory, technical findings, and filesystem audit results.

## JSON configuration

The default profile is deliberately neutral. Set delivery targets only when the brief or specification establishes them.

```json
{
  "profile_name": "delivery-review",
  "minimum_duration_seconds": 0.05,
  "maximum_duration_seconds": null,
  "expected_width": 1920,
  "expected_height": 1080,
  "expected_frame_rate": 25,
  "frame_rate_tolerance": 0.05
}
```

Use `null` to disable optional limits. The frame-rate comparison uses FFprobe's average frame rate and a tolerance; variable-frame-rate media needs contextual inspection.

## Python API example

Use the bundled implementation rather than regenerating equivalent utilities for routine work. Handle input and execution errors.

```python
from pathlib import Path
from scripts.core_editing import inventory, validate, make_report, write_json

media_root = Path("/path/to/media")
profile = {
    "expected_width": 1920,
    "expected_height": 1080,
    "expected_frame_rate": 25,
    "frame_rate_tolerance": 0.05
}
media_data = inventory(media_root, use_probe=True, timeout=30)
findings = validate(media_data, profile)
report = make_report(media_data, findings)
write_json(report, Path("reports/technical-report.json"))
```

For custom automation, pass subprocess arguments as a list, set a timeout, parse JSON defensively, and preserve the original media. Never run shell commands constructed from filenames or metadata.

## Report contract

The JSON schema is `schemas/report.schema.json`. Reports use stable finding codes and include severity, path, message, and evidence.

- `error`: a detectable condition requiring investigation.
- `warning`: a possible mismatch or quality-control concern.
- `info`: contextual information, not necessarily a defect.

A clean technical report does not certify a finished edit. Review the actual timeline and rendered output.

## Error handling

- Missing FFprobe: explain the dependency or use inventory with `--no-probe`; do not claim validation succeeded.
- Corrupt or unsupported media: retain the affected path and report the probe failure.
- Timeout: use bounded retries only when justified; do not launch unbounded parallel probes.
- Invalid profile: correct the JSON structure and rerun.
- Permission error: report the affected path; do not attempt privilege escalation.
- Empty inventory: confirm the selected directory, recursion scope, and supported extensions before concluding no media exists.

## Automated tests

Run from the skill directory:

```bash
python -m unittest discover -s tests -v
```

The tests use temporary files and mocked FFprobe responses. They do not require private user media or an installed FFmpeg binary. Add regression tests whenever validation rules or report fields change.

## Editorial decision framework

For substantive edit decisions:
1. Establish purpose, audience, intended effect, format, deadline, and constraints.
2. Inspect only accessible evidence: footage, audio, transcript, project, metadata, and notes.
3. Diagnose the actual issue: structure, information, performance, continuity, pace, sound, image, or delivery.
4. Compare viable alternatives and trade-offs.
5. Recommend a purposeful solution and identify technical or ethical risks.
6. Reassess the result in sequence context.

Protect factual meaning in documentary and interview work. Do not manufacture chronology, causality, attribution, or misleading statements through rearrangement. Adapt rhythm and visual grammar to the project rather than applying a universal fast-cut style.

## Timeline and media safety

- Preserve originals; default to read-only inspection and non-destructive editing.
- Keep source timecode separate from sequence timecode.
- Account for rational frame rates and variable-frame-rate sources.
- Treat insert, overwrite, ripple, roll, slip, slide, lift, extract, and delete as distinct operations.
- Check track targeting, sync locks, linked selection, handles, and downstream effects before timeline changes.
- Verify exports independently; a queued render is not a verified deliverable.
- Obtain explicit approval before destructive, irreversible, or externally consequential file operations.

## Evidence and final reporting

State what was inspected, which scripts ran, their outputs, what was verified, and what was not checked. Distinguish observed facts, user-reported information, editorial interpretation, and unknowns.

A technical inventory cannot judge story, performance, emotional effect, visual continuity, or whether a cut is right. A folder audit cannot prove a proprietary NLE timeline has no offline media. Never claim a tool ran or a file changed unless execution succeeded and the result was checked.

## Reference map

- `references/editorial-intelligence.md`: editorial judgement and initiative.
- `references/editing-fundamentals.md`: editing language, continuity, time, and shot function.
- `references/editing-workflows.md`: preparation, assembly, refinement, review, and handoff.
- `references/timeline-and-editing-operations.md`: timeline mechanics and safeguards.
- `references/sources.md`: technical documentation and source policy.


## Python package installation

The distribution is `core-editing` and its import package is `core_editing`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`. The installed API module is `core_editing.core_editing`.
