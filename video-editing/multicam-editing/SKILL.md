---
name: multicam-editing
version: 1.0.0
description: Judge an angle-by-angle multicamera programme for sync drift, wrong-speaker coverage, 180 degree and 30 degree breaches, mismatched cameras and ping-pong rhythm; rank each switch and propose the replacement angle, resync, grade or audio fix.
---

# Multicam Editing

<!-- import_package: multicam_editing -->

## Purpose

Multicam editing cuts one event, recorded by several cameras at once, into a single programme. The footage is the same moment seen from different places, so the failures are specific: an angle that is 3 frames out of sync with the audio, a close-up of the host while the guest is answering, two cameras on opposite sides of the line of action, a camera graded 900 K cooler than its neighbour, a cut to a camera that stopped recording, or a ping-pong of 1 second shots that reads as a tic. This skill examines each angle switch against those failures, ranks the switches by risk, and for each one that needs work offers the angle that would score lower, the resync window, the grade shift or the crossfade.

It analyses supplied annotations of angles, speech and segments. It does not decode footage, measure sync, recognise faces or hear audio. It does not choose cuts from scratch, cut within one camera (use the jump cut skill), judge scripted shot continuity across scenes (use the continuity skill) or design transitions.

## Editorial workflow

1. Name the intent: `conversation` (speaker coverage and eyelines matter most), `performance` (sync, audio and fast rhythm matter most, speaker logic is discounted to 0.3) or `presentation` (speaker coverage and steady holds matter most, up to 45 s).
2. Declare every camera as an angle: `shot_size`, the `subjects` it shows, `axis_side` (A, B or N for on the line), `camera_angle_deg` around the main subject, the `look` of that subject, and its `sync`, `available` footage ranges, `color` and `audio`.
3. Supply the `speech` timeline (who speaks from when to when) if there is any speech; without it speaker coverage is not scored.
4. Supply the programme as ordered `segments`, each naming its angle and its start and end on the programme timeline.
5. Declare covers only for things that exist: `reaction`, `audio_bridge`, `graded`, `sync_checked` or `cutaway`.
6. Run the analysis, read the component breakdown rather than only the risk number, and work through the numbered treatments: footage and sync first, then speaker, axis, eyeline, angle rule, hold, grade and audio.
7. Re-run, then watch each flagged cut at normal speed with sound on before accepting or overriding a verdict.

## Input contract

The request is a JSON object with `intent`, an optional `frame` object (`fps`, `width`, `height`; 25 fps is assumed and warned about when absent), at least two `angles` (at most 64) and at least two chronological, non-overlapping `segments` (at most 5000).

Each angle needs a unique `id`. Optional angle fields: `label`, `shot_size` (`extreme_wide` to `extreme_close`, seven steps), `subjects` (ids visible in frame), `primary_subject` (defaults to the first subject), `axis_side` (`A`, `B` or `N`), `camera_angle_deg` (0 to 360), `look` (`left`, `right` or `camera`), `sync` (`method` of `timecode`, `waveform`, `clap` or `manual`, optional `uncertainty_ms` 0 to 60000, `drift_ppm` 0 to 10000 and `reference_time_s`), `available` (sorted `{start, end}` ranges where the camera has footage), `color` (`temp_k` 1000 to 20000, `exposure_ev` -10 to 10, `color_space`), `audio` (`room_tone_db` -120 to 6, `source_id`) and `annotation_confidence` from 0 to 1.

Each segment needs a unique `id`, an `angle` id, and `start` and `end` in seconds with `end > start`. Optional: `covers` and `audio_source`. `speech` is a list of `{start, end, speaker_id}`; overlapping speakers are allowed.

Missing data is never treated as zero: that component is dropped from the average and lowers confidence. A component that does not apply, such as the eyeline match between two angles on the same person, is dropped from both the average and the confidence denominator. Unknown keys, booleans or text where numbers belong, undeclared angles, overlapping segments and duplicate ids are rejected with an `InputError` naming the field.

## Executable implementation

The standard-library package `multicam_editing` (Python 3.10+, no dependencies) runs from `video-editing/multicam-editing`:

```bash
python -m multicam_editing templates/multicam-analysis.json --format markdown
python -m multicam_editing request.json --profile-name live_music --fail-on needs_treatment
```

Exit status is 0 on success, 1 when `--fail-on` finds a cut at that verdict or worse, and 2 for invalid input. In Python, `multicam_editing.analyze(data, profile)` returns the report and `multicam_editing.markdown_report(report)` renders it. Profiles `interview_panel`, `live_music` and `lecture_event` live in `config/multicam-profiles.json`; every threshold below can be changed there.

### Scoring and confidence

Risk is the weighted mean, 0 to 100, of the nine components that are measurable for the cut: `speaker_match` 0.18, `sync` 0.16, `angle_rule` 0.12, `axis` 0.12, `eyeline` 0.10, `hold` 0.10, `color` 0.10, `audio` 0.08 and `availability` 0.04. Each component describes the incoming segment and the switch into it. Verdicts: below 25 `clean`, 25 to 45 `acceptable`, 45 to 75 `needs_treatment`, 75 or more `reject`. Two rules override the average: any single component of 0.6 or more forces `needs_treatment`, and `availability` or `sync` of 0.9 or more forces `reject`. Two consecutive segments on the same angle are `no_switch` and not scored.

- `sync` is the sync uncertainty plus drift, `drift_ppm` times the distance in seconds from `reference_time_s` taken at the far end of the segment. Defaults when `uncertainty_ms` is absent: `timecode` 10 ms, `waveform` 20 ms, `clap` 40 ms and `manual` 80 ms. The risk ramps from 40 ms to 125 ms, rounded from the published detectability limits for audio early or late against picture; both limits double on `wide` and `extreme_wide` shots, where lips cannot be read.
- `speaker_match` counts seconds of speech inside the segment with nobody speaking on screen, slice by slice for overlapping speakers. The first 2.5 s are free (6 s with a declared `reaction`), the risk is full at 8 s.
- `angle_rule` applies when two angles frame the same primary subject: a shortfall from 30 degrees at the same size, halved at one size step and zero from two steps. Angles on different subjects are not applicable.
- `axis` is 1.0 when the two angles sit on opposite sides (A and B); `N` never conflicts. A declared `cutaway` scales it to 0.30.
- `eyeline` applies to two people framed at `medium` or tighter: two looks in the same screen direction score 1.0, opposite looks or direct address 0.
- `hold` is 0 from 1.5 s, rises to 1.0 at 34 percent of that (0.51 s).
- `color` takes the worst of colour temperature (150 K free, full at 800 K), exposure (0.3 EV to 1.0 EV) and a `color_space` mismatch (1.0).
- `audio` takes the worst of an audio source change (0.7) and a room-tone step (2 dB free, full at 10 dB).
- `availability` ramps from half a frame to 0.5 s of the segment lying outside the `available` ranges.
- Confidence is the share of applicable weight with data times the lower annotation confidence; below 0.25 the verdict is `insufficient_annotation`.

Treatments are numbered fixes with parameters: `replace_unavailable_angle`, `resync_angle` (error in ms and frames, drift and check points), `cut_to_speaker` (speakers off screen plus up to three scored alternative angles), `use_same_side_angle` or `insert_neutral_angle` (1.5 s), `choose_opposite_look` or `mirror_incoming_angle`, `change_angle_or_size`, `lengthen_hold` (seconds short of 1.5 s), `match_grade` (temperature, exposure and colour-space conversion) and `bridge_audio` (120 ms crossfade, 400 ms for a source change or a room-tone step of 5 dB or more). Alternatives come from re-scoring the incoming segment with every other angle and keeping only those with footage for the whole segment and a lower risk.

The programme check adds speaker timing (a new speaker shown more than 0.5 s late, or never), ping-pong runs (4 or more cuts alternating between two angles, each held under 2 s), one angle holding more than 60 percent, unused angles, holds over 30 s, angles whose sync error at last use exceeds 40 ms, 90 s without a wide and more than 30 percent of cuts needing treatment.

## Editorial review and safeguards

Read the verdict as a ranking aid. A `clean` cut can still be wrong for the story, and a flagged cut can be right when the performance carries it. Override only after watching the cut at 1x speed with the audio on.

- Fails when `subjects` lists everyone in a wide but the speaker is a speck: the wide counts as showing the speaker. Keep wides short during a heated exchange.
- Fails when `axis_side` is annotated from the rig plan rather than the delivered picture; a flipped camera or a mirrored output changes the side.
- Sync figures are your estimate. Checking a waveform against the programme audio at two points, one at the start and one at the end of the take, is the only real test; `sync_checked` lowers the score by design, so do not declare it without doing the check.
- A mirror flip reverses text, logos and hair partings. Treat `mirror_incoming_angle` as the last option.
- Grading fixes temperature and exposure, not a different lens or a different key light.
- A swap suggestion only knows what you annotated. It cannot tell that the guest is mid-sneeze in the offered angle.

## Limitations

The analysis depends on the annotator, so a wrong `subjects` list or `axis_side` gives a confident wrong answer. It cannot see the picture, hear the audio, judge performances or measure sync, and it assumes one programme audio mix. The sync limits are rounded from published detectability figures, the other numeric defaults are practitioner heuristics for talk and performance coverage, not standards or measured audience responses; calibrate them with `references/calibration.md`.

## Python package installation

```bash
python -m pip install -e .
python -m pytest tests -q
```

The distribution is `multicam-editing` and the import package is `multicam_editing`.
