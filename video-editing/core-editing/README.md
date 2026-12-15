# Core Editing (2.0)

An application-independent editorial operating model plus read-only Python tools for media inspection, technical QC and project-folder auditing.

## What it does

- Inventories video, audio and image files with FFprobe metadata (bounded parallel probing).
- Checks frame rate (including variable frame rate), interlacing, display rotation, pixel aspect, odd dimensions, codec, pixel format, colour tags, audio presence and sample rate against a strict profile.
- Finds mixed frame rates, resolutions and sample rates across a folder, and possible duplicate files.
- Detects image sequences and reports missing or empty frames.
- Audits a project folder for duplicate names, case collisions, unsafe filenames, over-long paths and missing project files.
- Writes JSON and Markdown reports; `--fail-on` makes it usable in scripts.

2.0 fixes from 1.0: unparsable durations were silently ignored; an invalid profile crashed or was silently half-applied; only width, height and frame rate were checked; `report` ignored `--no-probe`; hidden files such as `._clip.mov` were probed as media and failed; symlinks pointing outside the folder were read; the exit code was 0 even with errors.

## Quick start

```bash
python -m pip install -e ../../common && python -m pip install -e .[test]
core-editing validate "/path/to/media" --preset web-1080p --fail-on error
core-editing report "/path/to/media" --output-dir reports/core-editing
python -m pytest tests -q
```

Requires Python 3.10+, standard library only; FFmpeg/FFprobe for stream checks. Direct use also works: `python scripts/core_editing.py ...`.

## Layout

`scripts/` holds the package (`profiles`, `probe`, `checks`, `scan`, `audit`, `report`, `core_editing` CLI), `config/` the default profile and presets, `schemas/report.schema.json`, `tests/`, and `references/` for editorial practice and QC notes. See `SKILL.md` for the full contract, finding codes and safety rules.

## Scope

Read-only on media and project files; reports go only where you point them. The audit looks at filesystem organisation and cannot prove that a timeline's media is online. Technical metadata cannot judge story, performance or creative quality.
