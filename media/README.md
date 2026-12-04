# OMNIEDIT Media Understanding

Local, read-only media inspection and analysis. Requires FFmpeg and FFprobe on PATH.
Install with `python -m pip install -e './media[test]'`. Optional visual and motion metrics:
`python -m pip install -e './media[vision,test]'`.

Run from the repository root (the CLI requires an explicit output path):

```bash
python -m media.annotate input.mp4 --output evidence.json
python -m media.annotate input.mp4 --output evidence.json --visual --motion
```

The output is a JSON evidence pack validated against `schemas/evidence.schema.json` in tests. It contains normalized FFprobe metadata, candidate
scene boundaries, audio loudness/silence/clipping/onset/rough-tempo metrics, and
optional sampled-frame and optical-flow measurements. The source is never modified.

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
