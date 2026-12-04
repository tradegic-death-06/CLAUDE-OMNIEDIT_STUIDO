# J-Cut and L-Cut

An advanced, annotation-driven toolkit for analysing split edits between picture and sound. It distinguishes incoming-audio prelaps (J-cuts), outgoing-audio postlaps (L-cuts), combined J+L transitions, and unrelated sound beds.

## What it analyses

- Picture cut boundaries across a single ordered picture lane.
- Audio clip placement and declared source-shot or source-scene provenance.
- J-cut lead duration and L-cut lag duration, in seconds, milliseconds and rounded frames when frame rate is supplied.
- Combined J+L transitions and overlapping dialogue review triggers.
- Declared source pre-roll and post-roll handle sufficiency.
- Prelaps that stop at the picture cut, which are not classified as complete J-cuts.
- Music, ambience and other audio crossing a cut without adjacent-scene provenance, kept separate from J/L classifications.
- Evidence-linked diagnostics, editorial review prompts, JSON and Markdown reports.

## Run

Python 3.10+, standard library only. Run from this directory:

```bash
python -m scripts.report_engine templates/jl-sequence.json --settings config/jl_settings.json --format markdown --output jl-report.md
python -m scripts.report_engine templates/jl-sequence.json --settings config/jl_settings.json --format json --output jl-report.json
python -m compileall -q scripts tests
python -m unittest discover -s tests -v
```

## Input model

The example in `templates/jl-sequence.json` is the canonical input. Supply:

- `duration_seconds` and optionally `frame_rate`.
- At least two chronological, non-overlapping picture clips in `shots`.
- Separately placed `audio_segments`, with sequence-relative start/end times.
- Audio provenance using `source_shot_id`, or `source_scene_id` where the adjacent picture clips belong to distinct declared scenes.

A J-cut is reported only when audio attributed to the incoming shot/scene begins before and continues after the picture cut. An L-cut is reported only when audio attributed to the outgoing shot/scene continues after that cut. A source-scene match is used only when the adjacent shots have different, explicitly supplied `scene_id` values. If source provenance is missing or ambiguous, the system does not guess.

## Scope boundary

This is an analysis tool for human-supplied timeline annotations. It does not open video/audio, listen to dialogue, identify speakers, measure loudness, inspect waveforms, infer source provenance, parse native NLE project files or make edits. It models one picture lane; overlapping picture clips and dissolves are not automatically classified. Findings are review prompts, not automatic creative decisions.


## Python package installation

Distribution: `j-cut-l-cut`; import package: `j_cut_l_cut`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
