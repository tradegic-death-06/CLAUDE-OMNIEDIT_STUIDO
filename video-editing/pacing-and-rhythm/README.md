# Pacing and Rhythm

An editorial timing skill for analysing and shaping shot duration, cut rhythm, sequence tempo, music alignment, and performance timing.

## What it covers

- Shot duration, cut intervals, cut density, and sequence-level tempo changes.
- Regular, varied, accelerating, decelerating, alternating, and disrupted rhythmic patterns.
- Music beat-grid comparison without forcing every cut onto a beat.
- Human-annotated pauses, reactions, gestures, breaths, and line endings.
- Evidence-linked diagnostics and alternative editorial review options.
- Emotional timing, comprehension, performance, and documentary integrity.

## Python toolkit

The standard-library implementation is in `scripts/`. Its entry point is `scripts/report_engine.py`.

```bash
python scripts/report_engine.py templates/pacing-analysis.json --format markdown --output pacing-report.md
python scripts/report_engine.py templates/pacing-analysis.json --format json --output pacing-report.json
python -m unittest discover -s tests -v
```

The toolkit analyses supplied sequence-relative timing metadata. It does not inspect media, detect beats, infer emotion, parse native NLE projects, or make edits. Its diagnostics are prompts for editorial review, not quality scores.

## Contents

- `SKILL.md` — operational editorial workflow and Python integration instructions.
- `config/` — neutral and format-oriented review profiles.
- `schemas/` — timeline input and analysis report contracts.
- `scripts/` — timeline, rhythm, tempo, music, performance, diagnostic, recommendation, and report modules.
- `templates/` — complete example analysis input.
- `tests/` — automated unit and pipeline tests.
- `references/` — editorial theory, timing practice, implementation limits, and research sources.
