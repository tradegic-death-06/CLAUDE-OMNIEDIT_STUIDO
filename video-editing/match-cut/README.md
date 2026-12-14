# Match Cut — Advanced Analysis Toolkit

Annotation-driven comparison of adjacent shots across graphic, composition, action, subject, eyeline, colour, direction, conceptual and audio dimensions. Version 2 names the kind of match, flags critical mismatches that an average would hide, and returns reframe, grade, flip and phase adjustments.

Run from this directory (Python 3.10+, standard library only):
```bash
python -m scripts.report_engine templates/match-cut-analysis.json --format json
python -m scripts.report_engine templates/match-cut-analysis.json --format markdown
python -m pytest tests -q
python -m compileall -q scripts tests
```
The tool analyses supplied metadata only; it does not decode footage/audio, infer semantics, parse NLE projects or make edits.


## Python package installation

Distribution: `match-cut`; import package: `match_cut`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
