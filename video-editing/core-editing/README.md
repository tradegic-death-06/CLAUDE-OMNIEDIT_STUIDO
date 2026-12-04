# Core Editing

Core Editing combines an application-independent editorial operating model with practical, read-only Python utilities for media inspection and technical quality control.

## Capabilities
- Editorial analysis of story, performance, pace, continuity, sound, and audience comprehension.
- Media inventory using Python and optional FFprobe.
- Technical validation of stream presence, duration, dimensions, and frame rate.
- Filesystem-level project folder audit.
- JSON and Markdown technical reports.
- Automated tests using Python's standard library.

## Quick start

Requirements: Python 3.10+. Install FFmpeg/FFprobe for stream metadata inspection. No third-party Python packages are required.

```bash
python scripts/core_editing.py inventory "/path/to/media" --output inventory.json
python scripts/core_editing.py validate "/path/to/media" --profile config/default_profile.json
python scripts/core_editing.py audit "/path/to/project" --output project-audit.json
python scripts/core_editing.py report "/path/to/media" --output-dir reports/core-editing
python -m unittest discover -s tests -v
```

Use `--no-probe` with `inventory` when FFprobe is unavailable. `validate` and `report` require FFprobe.

## Layout

```text
core-editing/
├── SKILL.md
├── README.md
├── scripts/
│   ├── __init__.py
│   └── core_editing.py
├── config/
│   └── default_profile.json
├── schemas/
│   └── report.schema.json
├── tests/
│   ├── __init__.py
│   └── test_core_editing.py
└── references/
    ├── editorial-intelligence.md
    ├── editing-fundamentals.md
    ├── editing-workflows.md
    ├── timeline-and-editing-operations.md
    └── sources.md
```

## Safety and scope

All bundled operations are read-only with respect to source media and project files. Reports are written only to the selected output path. The project audit checks filesystem organisation; it does not parse proprietary NLE project files or prove timeline media is online. Technical metadata cannot determine creative quality.

See `SKILL.md` for execution instructions, JSON configuration, Python API examples, error handling, editorial standards, and evidence boundaries.

## Python package

Distribution: `core-editing`; import package: `core_editing`. Install the shared foundation from the repository before installing this skill:

```bash
python -m pip install -e ../../common
python -m pip install -e .
```

The installed API is available from `core_editing.core_editing`.
