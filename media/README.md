# OMNIEDIT Media Understanding

Local, read-only media inspection and analysis. Requires FFmpeg and FFprobe on PATH.
Install with `python -m pip install -e './media[test]'`. Optional visual and motion metrics:
`python -m pip install -e './media[vision,test]'`. Python 3.11 or newer is recommended for the whole toolchain; this package declares `requires-python = ">=3.10"`.

After installation, commands work from any directory; `--output` is required:

```bash
python -m media.annotate input.mp4 --output evidence.json
media-annotate input.mp4 --output evidence.json
python -m media.annotate input.mp4 --output evidence.json --visual --motion
omniedit-media measure-cuts input.mp4 --cuts cuts.json --output measures.json
```

The `media-annotate` console script is an alias of `python -m media.annotate`. The evidence command writes a JSON evidence pack validated against `schemas/evidence.schema.json`.
It contains normalized FFprobe metadata, candidate scene boundaries, audio loudness/silence/clipping/onset/rough-tempo metrics, and optional sampled-frame and optical-flow measurements. The source is never modified.

## Measuring cut sides

`omniedit-media measure-cuts VIDEO --cuts cuts.json --output measures.json [--window 0.25] [--tone-window 0.5]`
measures each supplied cut on its tail and head. `cuts.json` contains
`{"cuts":[{"id":"c1","time":12.48}]}`; times are seconds on the video timeline,
strictly increasing and at least `window` seconds from either end. Audio is
decoded as mono 48 kHz float PCM. Each side reports `level_db` (window RMS),
`room_tone_db` (10th percentile of 20 ms RMS blocks), `silence_s` (continuous
near-cut audio below the estimated floor plus 6 dB), optional `state`
(`pause` or `noise`), `subject` (largest Haar frontal-face box or null), and
`subject_kind` (`face`). Top-level fields are `frame` (fps, width, height),
`cuts`, and `warnings`. Missing audio is represented by null audio measurements;
OpenCV is optional and missing face detection is reported as a warning. No speech
boundary, breath, mid-word, music, or semantic labels are inferred. Output is
validated against `schemas/measure-cuts.schema.json` in tests.

## Evidence boundaries

Scene boundaries are thresholded candidates, not verified edits. Audio onsets are
energy changes, not semantic beat labels. Tempo estimates can be ambiguous. Visual
metrics do not identify objects or people. Optical flow does not determine action
phase. The adapters preserve missing values and explicitly avoid inferring emotion,
story, intent, or recommended cuts.

## API

- `media.probe.probe_media`
- `media.scenes.detect_scenes`
- `media.audio.analyze_audio`
- `media.visual.analyze_visual` (optional vision extra)
- `media.motion.analyze_motion` (optional vision extra)
- `media.adapters.skill_evidence`
- `media.measure_cuts.measure_cuts`
