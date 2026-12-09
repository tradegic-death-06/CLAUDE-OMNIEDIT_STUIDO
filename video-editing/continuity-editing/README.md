# Continuity Editing

A standard-library Python toolkit that judges cuts between shots of one scene. For every cut it reports how likely the cut is to read as a continuity error, which rule is responsible (180 degree line, screen direction, eyeline, action phase, size and angle, position, props, wardrobe, light, sound, time of day), the fixes to try in priority order with numbers, and scene-level findings. It works from supplied annotations; it does not read pixels or audio.

## Quick start

Run from this directory:

```bash
python -m pip install -e ../../common   # needed for the shared Timeline field aliases
python -m pip install -e .
python -m continuity_editing templates/continuity-analysis.json --format markdown
python -m continuity_editing templates/continuity-analysis.json --profile-name action_sequence --fail-on needs_treatment
python -m pytest tests -q
```

Python 3.10 or newer. The import package is `continuity_editing`; the distribution is `continuity-editing`.

## Files

| Path | Purpose |
|---|---|
| `SKILL.md` | The skill: purpose, workflow, input contract, scoring rules, safeguards |
| `continuity_editing/` | `validation`, `rules`, `scoring`, `treatments`, `sequence`, `profiles`, `engine` |
| `config/continuity-profiles.json` | Profiles `dialogue_scene`, `action_sequence`, `loose_documentary` |
| `schemas/input.schema.json`, `schemas/report.schema.json` | Contracts for the request and the report |
| `templates/continuity-analysis.json` | Nine-shot, two-scene example that triggers `clean`, `needs_treatment`, `reject` and `scene_change` |
| `references/` | Fundamentals, space and direction, performance and action, set and sound, calibration, sources |
| `tests/` | Validation, rules, scoring, verdict, treatment, sequence, profile, CLI and schema tests |

## Profiles

`--profile-name` selects a profile from `config/continuity-profiles.json`; `--profile-file` points at another catalogue. `dialogue_scene` equals the built-in default (a test enforces that). Every field is bounded and unknown keys are rejected, so a typo cannot silently change a verdict.

## Exit codes

`0` success, `1` when `--fail-on needs_treatment|reject` finds a cut at that verdict or worse, `2` for invalid input or profile. `--output` refuses to overwrite the input file.

## Limitations

- Axis side, direction and eyeline come from the annotator; a wrong annotation gives a confident wrong verdict.
- Cuts between scenes are reported as `scene_change` and not scored.
- Numeric defaults are practitioner heuristics for scripted coverage. See `references/calibration.md` before relying on them for other genres.
- The report ranks risk; it never edits media and never replaces watching the cut.
