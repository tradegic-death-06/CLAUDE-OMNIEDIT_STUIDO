# Advanced Pacing Diagnostics

## Analysis architecture

The toolkit separates deterministic calculations from editorial interpretation:

1. `timeline_engine.py` normalizes shot boundaries, derives cut events, and reports gaps or overlaps.
2. `rhythm_engine.py` describes cut-interval variation, repeated runs, and broad interval trends.
3. `tempo_engine.py` measures cut density within supplied or fixed-duration sections.
4. `music_engine.py` compares cut positions with a supplied constant-BPM beat grid.
5. `performance_engine.py` locates human-supplied performance markers relative to cut boundaries.
6. `pacing_diagnostics.py` combines evidence into review findings using a configurable profile.
7. `recommendation_engine.py` maps finding codes to alternative editorial checks and cautions.
8. `report_engine.py` produces JSON and Markdown output.

## Why there is no universal pace score

A single score would conceal important distinctions. High cut density may accompany a calm montage, while a sustained shot can feel urgent because of movement, sound, or performance. The report exposes separate measurements and findings rather than collapsing them into a quality score.

## Threshold policy

Profile thresholds are review triggers only. The neutral profile's short-shot and long-shot boundaries are configurable and should be adapted to format and purpose. A threshold crossing is not an instruction to trim or extend a shot.

## Reproducibility

For a reproducible report, record the timeline export or manually prepared JSON and its revision; whether timestamps are sequence-relative; sequence frame rate and conversion; source of BPM and beat offset; annotation source and timebase for performance markers; and selected diagnostic profile/version.

## Known limits

The tools do not inspect picture or sound, calculate motion vectors, transcribe dialogue, detect emotion, infer audience attention, parse proprietary NLE projects, or make timeline changes. They do not model multiple video tracks, nested sequences, retiming, speed ramps, freeze frames, or tempo maps. Gaps and overlaps are reported from a flattened shot list and may be intentional in a multi-track edit.

## Extension discipline

Add capabilities only when input data can support them and tests can verify them. A new detector should state required evidence, output fields, false-positive risks, and human-review boundary. Do not create confidence values that imply semantic certainty unsupported by the data.
