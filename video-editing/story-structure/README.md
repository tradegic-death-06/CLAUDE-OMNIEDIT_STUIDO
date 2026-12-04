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

The Python toolkit now includes deterministic outline checks plus advanced diagnostics: explicit dependency graphs, beat-map extraction, alternative scene-order validation, storyline-thread coverage, and descriptive pacing statistics. These utilities inspect structured story data; they do not score artistic quality, infer emotion, or inspect source footage.

### Run

```bash
python scripts/story_analyzer.py templates/story-outline.json --format markdown
python scripts/story_tools.py templates/story-outline.json --output advanced-report.json
python scripts/story_tools.py templates/story-outline.json --order S01 S02 S03
python -m unittest discover -s tests -v
```

Python 3.9+ is recommended. The core analyzer uses only the Python standard library.

## Files

- `SKILL.md` — Claude's operating instructions and usage examples.
- `scripts/story_analyzer.py` — baseline outline validation and report generation.
- `scripts/story_tools.py` — advanced graph, beat, order, thread, and pacing diagnostics.
- `tests/test_story_tools.py` — advanced utility tests.
- `config/story_profiles.json` — format-specific review profiles.
- `schemas/story.schema.json` — JSON Schema for story outline data.
- `schemas/analysis-report.schema.json` — JSON Schema for analysis output.
- `templates/` — starter story outline, beat sheet, and scene breakdown.
- `tests/` — automated unit tests.
- `references/` — narrative architecture, beats, character/conflict, documentary ethics, pacing, advanced diagnostics, and sources.

## Design boundaries

This tool analyzes structured notes supplied by the user. It does not transcribe media, inspect video files, determine whether a performance is emotionally authentic, or parse proprietary editing-project formats. It never changes source media. Documentary evidence references are metadata supplied by the creator and are not independently verified by the script.

## Related skill

[Core Editing](../core-editing/README.md) provides broader editorial judgement and technical media utilities. Story Structure concentrates on narrative architecture and progression.
## Python package

Distribution: `story-structure`; import package: `story_structure`. Install the shared foundation from the repository before installing this skill:

```bash
python -m pip install -e ../../common
python -m pip install -e .
```
