# Skill 7: Smash Cut, status

Version 2.0.0.

## Implemented
- Strict input validation (unknown fields, booleans, numeric strings, NaN, overlap, duplicate ids all rejected; the first problem of every shot is reported together).
- Six graded contrast components with a clear "no data" state that is excluded from the score and lowers confidence.
- Profile-aware verdicts and recommendations (threshold, moderate ratio, loudness limit, setup and payoff guides).
- Diagnostics, concrete treatments, frame-snapped timing alternatives (earlier and later, with handle flags) and sequence findings for overuse, clustering and repeated drivers.
- JSON and Markdown reports, JSON Schemas for the shot, transition and report, CLI exit codes 0, 1 and 2.
- Profile catalogue embedded in code and kept identical to `config/smash-cut-profiles.json` by a test.

## Fixed from 1.x
- Missing annotations were scored as zero contrast and dragged scores down.
- Tonal, visual, emotional and narrative contrast were string inequality, so any wording change was a full contrast.
- Recommendation thresholds ignored the profile, so comedy and drama disagreed with their own verdicts.
- Positive timing offsets were silently dropped; gaps between shots were silently allowed.
- About a dozen duplicate engine modules had drifted from the main engine.
- The shot schema accepted unknown fields; the schema id was misspelled; the CLI profile path only worked from one directory.

## Verification
- 89 tests: validation, vocabulary, profiles, each component including missing data, scoring and verdicts, timing, diagnostics, sequence findings, CLI, schemas and the shared-timeline adapter.

## Known limitations
Annotations only: no footage or waveform is read. Weights, curves and per-minute guides are uncalibrated heuristics. Emotion coordinates are rough approximations. Comedy timing, performance and cultural context are not judged.
