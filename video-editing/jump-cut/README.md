# Jump Cut

A standard-library Python toolkit that judges cuts made inside one camera setup. For every cut it reports how likely the cut is to read as a glitch, which part of the cut is responsible (picture, speech, room tone, pause, motion, time skipped), the fixes to try in priority order with numbers, and sequence-level cadence problems. It works from supplied measurements and annotations; it does not read pixels or audio.

## Quick start

Run from this directory:

```bash
python -m pip install -e ../../common   # only needed for shared Timeline input
python -m pip install -e .
python -m jump_cut templates/jump-cut-analysis.json --format markdown
python -m jump_cut templates/jump-cut-analysis.json --profile-name vlog_fast --fail-on needs_treatment
python -m pytest tests -q
```

Python 3.10 or newer. The import package is `jump_cut`; the distribution is `jump-cut`.

## Files

| Path | Purpose |
|---|---|
| `SKILL.md` | The skill: purpose, workflow, input contract, scoring rules, safeguards |
| `jump_cut/` | `validation`, `geometry`, `audio`, `scoring`, `treatments`, `cadence`, `profiles`, `engine` |
| `config/jump-cut-profiles.json` | Profiles `talking_head`, `interview`, `vlog_fast`, `stylistic` |
| `schemas/input.schema.json`, `schemas/report.schema.json` | Contracts for the request and the report |
| `templates/jump-cut-analysis.json` | Seven-segment interview example that triggers `clean`, `needs_treatment`, `reject` and `continuous_edit` |
| `references/` | Fundamentals, picture, audio, cadence, calibration and sources |
| `tests/` | Validation, geometry, audio, scoring, verdict, treatment, cadence, CLI and schema tests |

## Profiles

`--profile-name` selects a profile from `config/jump-cut-profiles.json`; `--profile-file` points at another catalogue. `talking_head` equals the built-in default (a test enforces that). Every field is bounded and unknown keys are rejected, so a typo cannot silently change a verdict.

## Exit codes

`0` success, `1` when `--fail-on needs_treatment|reject` finds a cut at that verdict or worse, `2` for invalid input or profile. `--output` refuses to overwrite the input file.

## Limitations

- Subject height from a face box is not body size; moving subjects make `scale_change` unreliable.
- Edge states (`mid_word`, `word_boundary`, `breath`, `pause`) must come from a transcript or waveform check by the annotator.
- Numeric defaults are practitioner heuristics for talking-head material. See `references/calibration.md` before relying on them for other genres.
- The report ranks risk; it never edits media and never replaces watching the cut.
