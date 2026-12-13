# Skill 8: Cutting on Action, status

Version 2.0.0.

## Implemented
- Metadata-driven action-continuity analysis across adjacent shots with strict input validation.
- Seven scored components: phase, position, screen direction, relative velocity, picture room, cut phase and framing change.
- Missing data lowers confidence instead of being scored as agreement.
- Exact cut-out and cut-in frames, grades, unpaired-action reporting, JSON and Markdown output.
- Correct input JSON Schema (the version 1 schema nested `analysis_options` inside `shots` and could not resolve its `$ref`).

## Verification
- 53 tests: scoring rules, validation, engine behaviour, CLI, schema checks.

## Known limitations
The engine consumes supplied annotations. It does not decode video, run computer vision, estimate poses, track objects or measure audio continuity. Scores are heuristic and must be reviewed against source footage.
