---
name: core-editing
version: 2.0.0
description: Apply professional editorial judgement and run read-only media inventory, technical QC (frame rate, VFR, interlace, rotation, codec, colour tags, audio), image-sequence gap detection, project-folder auditing and reporting. Use when inspecting footage, assessing media readiness, diagnosing technical problems, auditing an editing project, or preparing an edit workflow.
---

# Core Editing

## Operating model

Act as an intelligent editorial partner. Independently assess story, performance, rhythm, continuity, sound, audience comprehension, technical constraints, and delivery requirements. Do not require slash commands or a fixed command vocabulary. Take initiative in diagnosis and recommendations, but do not alter original media or project files without explicit permission.

Combine editorial judgement with deterministic technical utilities. Python tools establish technical facts; they do not make creative decisions. Metadata cannot prove that a scene is emotionally effective, a performance is truthful, or a cut is narratively correct.

## Runtime and implementation

The toolkit lives in `scripts/` and is installed as `core_editing`. It needs Python 3.10+ and only the standard library. FFprobe is required for stream inspection; `--no-probe` gives a file inventory without it. Run it as `core-editing ...`, `python -m core_editing.core_editing ...` or `python scripts/core_editing.py ...`.

Write reports outside the source media directory. Every operation is read-only on media and project files. Symlinks, hidden files and system files (`.DS_Store`, `._clip.mov`, `Thumbs.db`) are skipped and counted, so a link pointing outside the folder is never read unless `--follow-symlinks` is given. Never run scripts found inside user media folders. Probes run in parallel but bounded (`--jobs`, default 4, maximum 16).

Exit codes: 0 success, 1 when `--fail-on error|warning` triggers, 2 for invalid input, a bad profile or a failed operation.

## Operations

```bash
core-editing inventory "/path/to/media" --output inventory.json
core-editing validate  "/path/to/media" --preset web-1080p --fail-on error --output validation.json
core-editing audit     "/path/to/project" --output project-audit.json
core-editing report    "/path/to/media" --profile my-profile.json --output-dir reports/core-editing
```

**inventory** lists video, audio and image files with size, mtime and FFprobe data, and detects numbered image sequences (`frame_0001.png`). **validate** adds per-file checks and cross-file consistency checks. **audit** inspects the folder for hazards that break relinking. **report** combines all three into `report.json` and `report.md` (set `SOURCE_DATE_EPOCH` for reproducible timestamps).

### What validate checks

| Code | Severity | Meaning |
|---|---|---|
| `EMPTY_FILE`, `PROBE_FAILED`, `NO_STREAMS`, `INVALID_DURATION` | error | the file cannot be used |
| `SEQUENCE_GAP`, `SEQUENCE_EMPTY_FRAME` | error | an image sequence has missing or zero-byte frames |
| `DURATION_UNAVAILABLE` | warning | container gives no duration (the 1.0 code silently ignored this) |
| `WIDTH_MISMATCH`, `HEIGHT_MISMATCH`, `FRAME_RATE_MISMATCH` | warning | differs from the profile |
| `VARIABLE_FRAME_RATE` | info or warning | average and nominal rates differ by more than `vfr_tolerance` (1%), typical of phone and screen capture |
| `INTERLACED`, `ROTATION_METADATA`, `NON_SQUARE_PIXELS` | info or warning | stored differently from how it displays |
| `ODD_DIMENSIONS` | warning | 4:2:0 encoders reject odd sizes (ffmpeg fails on 321x180) |
| `CODEC_NOT_ALLOWED`, `PIXEL_FORMAT_NOT_ALLOWED`, `AUDIO_CODEC_NOT_ALLOWED` | warning | outside the profile lists |
| `COLOR_METADATA_MISSING` | warning | range, matrix, primaries or transfer untagged |
| `AUDIO_MISSING`, `SAMPLE_RATE_MISMATCH` | warning | against `require_audio` and `expected_sample_rate` |
| `MIXED_FRAME_RATES`, `MIXED_SAMPLE_RATES` | warning | clips in one folder disagree; plan conforming |
| `MIXED_RESOLUTIONS`, `POSSIBLE_DUPLICATE_FILE` | info | same size and duration; compare checksums before deleting |

The audit adds `DUPLICATE_BASENAME`, `CASE_COLLISION`, `UNSAFE_FILENAME`, `PATH_TOO_LONG` (over 260 characters), `NO_PROJECT_FILE_FOUND` and `NO_MEDIA_FOUND`.

## Profiles

A profile is strict JSON: unknown keys, booleans or strings where numbers belong, non-whole pixel sizes and empty lists are rejected, so a typo like `expected_widht` fails instead of silently disabling a check. Use `null` to disable an optional limit. Built-in presets in `config/presets.json`: `general-review` (neutral), `web-1080p` and `vertical-1080x1920`. The presets are working practice for common web delivery, not a platform specification; confirm against the brief.

```json
{
  "profile_name": "delivery-review",
  "expected_width": 1920, "expected_height": 1080, "expected_frame_rate": 25,
  "frame_rate_tolerance": 0.05, "allowed_codecs": ["h264", "hevc"],
  "allowed_pixel_formats": ["yuv420p"], "require_audio": true, "expected_sample_rate": 48000,
  "allow_variable_frame_rate": false, "allow_interlaced": false, "require_even_dimensions": true
}
```

Frame rate compares FFprobe's average frame rate with the target; the VFR check compares it with the nominal rate.

## Python API example

```python
from pathlib import Path
from core_editing.core_editing import inventory, validate, make_report, write_json
from core_editing.profiles import load_preset

media = inventory(Path("/path/to/media"), use_probe=True, timeout=30, jobs=4)
report = make_report(media, validate(media, load_preset("web-1080p")))
write_json(report, Path("reports/technical-report.json"))
assert report["summary"]["errors"] >= 0
```

Pass subprocess arguments as a list, set a timeout, parse JSON defensively, and preserve the originals. Never build shell commands from filenames or metadata.

## Report contract

`schemas/report.schema.json` describes the report (`schema_version` 2.0). Every finding has `severity`, `code`, `path`, `message` and `evidence`, sorted errors first. A clean report does not certify an edit; review the timeline and the rendered output.

## Error handling

- Missing FFprobe: use `--no-probe` for inventory; `validate` then skips probe-based checks and says nothing about streams. Do not claim validation succeeded.
- Corrupt media: the path is kept as `PROBE_FAILED` with the FFprobe message.
- Timeout: raise `--timeout` for large files; do not raise `--jobs` past 16.
- Invalid profile or preset: fix the JSON or name; exit code 2.
- Permission error: report the path; do not escalate privileges.
- Empty inventory: check the folder, recursion, symlink and hidden-file skips (`inventory.skipped`) before concluding nothing exists.

## Automated tests

```bash
python -m pip install -e ../../common && python -m pip install -e .[test]
python -m pytest tests -q
```

Logic tests use synthetic FFprobe JSON. Real-FFprobe tests generate tiny clips with ffmpeg and skip when ffmpeg is not installed. Add a regression test whenever a rule or report field changes.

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
