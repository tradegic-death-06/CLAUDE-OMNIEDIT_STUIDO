# Pacing and Rhythm

An advanced editorial timing skill for analysing shot duration, cut rhythm, sequence tempo, supplied musical timing metadata, annotated performance events and alternative cut positions.

## Advanced capabilities

- Descriptive rhythmic analysis: interval distribution, repeated runs, possible alternation, clusters and transitions.
- Section-level cut density and pacing changes.
- Constant-BPM or piecewise tempo-map comparison.
- Meter, beat subdivisions, annotated accents and musical phrase-boundary proximity.
- Human-annotated pauses, reactions, gestures, breaths, dialogue events and event durations.
- Evidence-linked diagnostics and contextual comparison of candidate cut positions.
- JSON and Markdown reporting with configurable review profiles.

## Python toolkit

Standard-library Python; Python 3.10 or newer. Main entry point: scripts/report_engine.py.

~~~bash
python scripts/report_engine.py templates/pacing-analysis.json --format markdown --profile config/pacing_profiles.json --profile-name neutral --output pacing-report.md
python scripts/report_engine.py templates/pacing-analysis.json --format json --output pacing-report.json
python -m compileall -q scripts tests
python -m unittest discover -s tests -v
~~~

The toolkit evaluates supplied sequence-relative timing metadata. It does not inspect media, detect beats, transcribe dialogue, infer emotion, parse native NLE projects or make edits. Findings are editorial review prompts, not creative-quality scores.

## Contents

- SKILL.md — operating principles, workflow, JSON structures, Python integration and limitations.
- config/ — configurable review profiles.
- schemas/ — timeline input and report contracts.
- scripts/ — timeline, rhythm, tempo, music, performance, diagnostic, recommendation and reporting modules.
- templates/ — advanced example input.
- tests/ — unit and pipeline regression tests.
- references/ — editorial theory, music timing, performance practice, diagnostics and sources.


## Python package installation

Distribution: `pacing-and-rhythm`; import package: `pacing_and_rhythm`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
