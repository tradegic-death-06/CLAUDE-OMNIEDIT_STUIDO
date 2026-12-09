---
name: jump-cut
version: 1.0.0
description: Judge cuts inside one camera setup, where time disappears but the frame barely changes; rank how likely each cut is to read as a glitch and prescribe the reframe, audio fade or pause change that fixes it.
---

# Jump Cut

<!-- import_package: jump_cut -->

## Purpose

A jump cut joins two pieces of the same camera setup so that time vanishes while the picture hardly changes. Editors use it to remove pauses and false starts from dialogue, to compress time, to delete a section without a cutaway, or as a deliberate rhythmic style. The same cut is invisible in one interview and a glaring glitch in another. This skill decides which, cut by cut, and says what to do about it.

It analyses supplied measurements and annotations of each segment edge. It does not decode footage, listen to audio, detect words or predict audience response. It does not cover cuts between clearly different shots (use the match cut or smash cut skills) and it is not a transition designer.

## Editorial workflow

1. Name the intent for the whole sequence: `tighten` (invisible dialogue repair), `time_compress` (time skips are expected) or `stylistic` (the jump should be seen).
2. List every segment with timeline `start`/`end` and, when known, `source_id`, `source_in`, `source_out`, so the removed source time is measured rather than guessed.
3. Measure each segment on the delivered frame: subject centre and height, then the audio at both edges (level, room tone, silence, spoken state).
4. Run the analysis and read the component breakdown, not only the risk number. A risk of 20 with `speech_integrity` 1.0 is a failed cut.
5. Fix in priority order: a word cut in half, the picture, the audio fade, the pause length, then the audio lead.
6. Re-run, then play every flagged cut in context at normal speed with headphones before accepting or overriding the verdict.

## Input contract

The request is a JSON object with an `intent`, a `frame` object (`fps`, `width`, `height`) and at least two chronological, non-overlapping `segments`. Each segment needs a unique `id`, `start` and `end` in seconds with `end > start`.

Optional per-segment fields: `source_id`, `source_in`, `source_out` (all three together; the range divided by `speed` must match the timeline duration within max(1 frame, 0.002 s)), `setup_id` (same camera position and lens), `subject` (`cx`, `cy` as 0 to 1 fractions of the frame, `height` as a fraction of frame height), `camera_angle_deg` (bearing 0 to 360), `source_resolution`, `applied_scale` (digital punch-in already used, 1 to 8), `audio.head` and `audio.tail` (each with `level_db`, `room_tone_db`, `silence_s` and `state`), `motion.head`/`motion.tail` (`still` or `moving`), `cover_before` (`cutaway`, `overlay`, `transition`, `audio_bridge`, `punch_in`) and `annotation_confidence` from 0 to 1. Valid edge states are `pause`, `breath`, `word_boundary`, `mid_word`, `music` and `noise`.

Missing data is never treated as zero: that component is dropped from the average and lowers confidence. Unknown keys, booleans or text where numbers belong, overlapping segments and a source range that disagrees with the timeline are rejected with an `InputError` naming the field.

## Executable implementation

The standard-library package `jump_cut` (Python 3.10+, plus `omniedit-common` only for shared timeline input) runs from `video-editing/jump-cut`:

```bash
python -m jump_cut templates/jump-cut-analysis.json --format markdown
python -m jump_cut request.json --profile-name vlog_fast --fail-on needs_treatment
```

Exit status is 0 on success, 1 when `--fail-on` finds a cut at that verdict or worse, and 2 for invalid input. In Python, `jump_cut.analyze(data, profile)` returns the report and `jump_cut.markdown_report(report)` renders it. Profiles `talking_head`, `interview`, `vlog_fast` and `stylistic` live in `config/jump-cut-profiles.json`; every threshold below can be changed there.

### Scoring and confidence

Risk is the weighted mean, 0 to 100, of six components that are measurable for the cut: `visual_pop` 0.30, `speech_integrity` 0.22, `audio_edge` 0.18, `pause_rhythm` 0.12, `motion_integrity` 0.10 and `time_gap` 0.08. Verdicts: below 25 `clean`, 25 to 45 `acceptable`, 45 to 75 `needs_treatment`, 75 or more `reject`. Three rules override the average: any single component of 0.6 or more forces `needs_treatment`; a cut through a word or repeated source footage forces `reject`; a source continuous across the boundary is `continuous_edit`.

- `visual_pop` saturates when the subject moves 0.06 frame heights between segments, never drops below 0.25 for an identical frame, and is relieved by 85 percent once the subject size changes by 15 percent. For different setups the 30 degree rule applies: the shortfall from 30 degrees is the pop, relieved the same way by size change.
- `audio_edge` is the larger of the level step (3 dB free, full at 15 dB) and the room-tone step (3 dB free, full at 12 dB).
- `pause_rhythm` compares the silence left at the cut with 0.12 to 0.6 s; the target is 0.25 s.
- Confidence is the share of weight with data times the lower annotation confidence; below 0.25 the verdict is `insufficient_annotation`.

Treatments are ordered fixes with numbers: `move_cut_to_word_edge`, `punch_in` (the smallest of 1.10, 1.15, 1.20, 1.25 that reaches a 15 percent size change, with the source resolution limit), `change_camera_angle_or_size`, `cutaway` for 3 s or more of removed time, `audio_crossfade` (10 ms, or 80 ms when the room tone differs), `trim_pause` or `add_pause`, `audio_lead_bridge` (150 ms) and `cut_on_settled_frame`. The cadence check flags more than 30 cuts per minute, segments under 0.6 s, runs longer than 3 unreframed cuts, strict in-out alternation over 4 cuts and segment lengths varying by less than 15 percent.

## Editorial review and safeguards

Read the verdict as a ranking aid. A `clean` cut can still be wrong for the scene, and a flagged cut can be right when the performance carries it. Override only after watching the cut at 1x speed.

- Fails when the subject box was measured before an existing reframe: measure on the delivered frame and record the zoom in `applied_scale`.
- Fails when a face box stands in for a moving body; the height then jitters and `scale_change` is meaningless.
- Do not use for cuts between different shots, locations or cameras more than 30 degrees apart.
- A recommended punch-in must stay within `source_limit`; beyond it the picture is upscaled and soft. Prefer a cutaway in that case.
- Do not repeat one punch-in step on every cut: the `mechanical_alternation` and `unvaried_jump_run` findings exist because a fixed pattern becomes visible.
- Keep at least one frame of handle for fades; the crossfade values assume overlapping audio on both sides.

## Limitations

Edge states come from the annotator, so `mid_word` and `word_boundary` are only as good as the transcript or waveform check behind them. Numeric defaults are practitioner heuristics for talking-head material, not standards or measured audience responses; calibrate them in `references/calibration.md`. The report cannot judge acting, eyeline or whether the removed words changed the meaning.

## Python package installation

```bash
python -m pip install -e ../../common
python -m pip install -e .
python -m pytest tests -q
```

The distribution is `jump-cut` and the import package is `jump_cut`.
