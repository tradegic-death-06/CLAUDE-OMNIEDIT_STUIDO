# Internal Status — Skill 9: Cutaways and B-Roll

## Current state

- Version 2.0.0 (rebuild of the 1.0 GPT-era skill). Scope: `video-editing/cutaways-and-b-roll/` only.
- Tests: 81, including schema validation of the examples and reports, CLI exit codes and profile/config equality.
- Per-skill CI matrix runs this suite on every pull request.

## Known boundaries

- Metadata only; no frame, audio or speech analysis.
- Lexical relevance; synonyms must be supplied.
- `verified_context`, `footage_kind` and `rights` are user assertions.
- Scores and thresholds are uncalibrated; see `references/calibration.md`.
- Greedy timeline-order selection, not a global optimum.
