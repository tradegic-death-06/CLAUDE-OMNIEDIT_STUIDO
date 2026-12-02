# Emotional Beat Building

An advanced editorial decision-support skill for designing, mapping and diagnosing emotional progression across a video sequence.

## Capabilities
- Model multiple emotions, including anger, joy, sadness, fear, tension, surprise, confusion, relief, hope, nostalgia, disgust and pride.
- Represent mixed emotional states and deliberate mood changes.
- Map emotional beats to sequence-relative time, intended intensity and narrative function.
- Analyse progression, peaks, releases, transitions and contrast.
- Relate human-supplied performance, visual and sound annotations to emotional beats.
- Generate evidence-linked diagnostics and editorial review prompts.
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
The input contains a title, positive sequence duration, and ordered emotional beats. Each beat has a unique ID, start/end seconds, one or more emotion labels, intensity from 0 to 10, and optional purpose, transition rationale, performance annotations and audiovisual cues. All times use one sequence-relative timebase.

## Important boundary
The toolkit does not watch footage, recognise facial expressions, infer a person's internal state, measure audience emotion, analyse waveforms, or modify an editing timeline. Emotion labels and annotations are editorial hypotheses supplied by a human. The report describes those inputs and flags structural questions; it does not declare what viewers must feel.

See [SKILL.md](./SKILL.md) for the operating method and [references/](./references/) for the editorial framework.
