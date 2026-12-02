# Story Structure

**Story Structure** is the second skill in the Video Editing collection. It helps Claude analyze, design, compare, and revise the narrative architecture of films and videos.

## What it covers

- Narrative purpose, premise, and central question.
- Story beats, turning points, scenes, and sequences.
- Character goals, obstacles, choices, and change.
- Conflict, stakes, causality, and information release.
- Pacing diagnostics based on scene and beat data.
- Documentary, interview, educational, promotional, short-form, and episodic structures.
- Structured story reports in JSON or Markdown.

## Practical implementation

The included Python utility performs deterministic structural checks on a supplied story outline. It identifies missing fields, repeated scene summaries, incomplete documentary evidence references, and duration totals. It does not score artistic quality or infer emotion.

### Run

```bash
python scripts/story_analyzer.py templates/story-outline.json --format markdown
python -m unittest discover -s tests -v
```

Python 3.9+ is recommended. The core analyzer uses only the Python standard library.

## Files

- `SKILL.md` — Claude's operating instructions and usage examples.
- `scripts/story_analyzer.py` — reusable analysis and report-generation implementation.
- `config/story_profiles.json` — format-specific review profiles.
- `schemas/story.schema.json` — JSON Schema for story outline data.
- `schemas/analysis-report.schema.json` — JSON Schema for analysis output.
- `templates/` — starter story outline, beat sheet, and scene breakdown.
- `tests/` — automated unit tests.
- `references/` — narrative architecture, beats, character/conflict, documentary ethics, pacing, and sources.

## Design boundaries

This tool analyzes structured notes supplied by the user. It does not transcribe media, inspect video files, determine whether a performance is emotionally authentic, or parse proprietary editing-project formats. It never changes source media. Documentary evidence references are metadata supplied by the creator and are not independently verified by the script.

## Related skill

[Core Editing](../core-editing/README.md) provides broader editorial judgement and technical media utilities. Story Structure concentrates on narrative architecture and progression.