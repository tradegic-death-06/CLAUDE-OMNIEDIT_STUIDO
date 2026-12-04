# Emotional Beat Building

An advanced editorial decision-support toolkit for designing, mapping and diagnosing emotional progression across video sequences.

## Capabilities
- Model multiple and mixed emotions, including anger, joy, sadness, fear, tension, surprise, confusion, relief, hope, nostalgia, disgust, pride, affection and grief.
- Map timecoded beats, sections, narrative functions and intended emotional intensity.
- Distinguish emotional change from intensity escalation or release, including shifts that retain the same emotion.
- Analyse progression, peaks, local intensity slopes, annotation coverage and declared resolution.
- Compare optional valence/arousal profiles without treating them as psychological measurements.
- Review supplied performance, visual and sound annotations.
- Generate evidence-linked diagnostics and bounded editorial recommendations.
- Export JSON and Markdown reports.

## Toolkit
Python 3.10+, standard library only. Run commands from this directory:

```bash
python -m scripts.report_engine templates/emotional-sequence.json --profiles config/emotional_profiles.json --format markdown --output emotional-report.md
python -m scripts.report_engine templates/emotional-sequence.json --profiles config/emotional_profiles.json --format json --output emotional-report.json
python -m compileall -q scripts tests
python -m unittest discover -s tests -v
```

## Input contract
Provide a title, finite positive sequence duration and ordered non-overlapping beats. Each beat requires a unique ID, valid start/end seconds, one or more emotion labels and an intensity from 0 to 10. Optional sections are ordered, non-overlapping named time ranges. All times use one sequence-relative timebase. Gaps are permitted and reported; the weighted intensity mean excludes unannotated gaps and reports annotation coverage separately.

## Important boundary
The toolkit does not watch footage, recognise facial expressions, infer a person's internal state, measure audience emotion, analyse waveforms or modify an editing timeline. Emotion labels, intensity values and cues are editorial annotations supplied by a human. Findings are review prompts, not automatic edit decisions.

See [SKILL.md](./SKILL.md) for the operating method and [references/](./references/) for the editorial framework.

## Python package

Distribution: `emotional-beat-building`; import package: `emotional_beat_building`. Install the shared foundation from the repository before installing this skill:

```bash
python -m pip install -e ../../common
python -m pip install -e .
```
