---
name: continuity-editing
version: 1.0.0
description: Judge whether cuts inside a scene keep space, direction, eyelines, action, props, light and sound consistent; rank each cut's chance of reading as a continuity error and prescribe the neutral shot, flip, trim or grade that fixes it.
---

# Continuity Editing

<!-- import_package: continuity_editing -->

## Purpose

Continuity editing makes separate takes feel like one unbroken space and time. The audience should never stop to ask which side a character stands on, why a glass is suddenly full, or why the window light changed between two lines of dialogue. A break pulls attention to the edit, and one unnoticed prop slip is cheap while a flipped screen direction in a chase is not. This skill decides, cut by cut, whether the break will be noticed, which rule is responsible, and what to do about it.

It analyses supplied annotations of each shot. It does not decode footage, recognise faces or props, listen to audio or predict audience response. It does not judge cuts between different scenes (those are reported as `scene_change` and left unscored), it does not cover cuts inside one camera setup (use the jump cut skill) and it does not design transitions.

## Editorial workflow

1. Name the intent for the whole sequence: `dialogue` (eyelines and axis matter most), `action` (screen direction and action phase matter most) or `montage` (continuity is deliberately loose).
2. Give every shot a `scene_id`, timeline `start` and `end`, and a `subject_id` for the person or object the audience follows.
3. Annotate the spatial facts on the delivered frame: `axis_side` (A or B of the 180 degree line), `camera_angle_deg`, `shot_size`, `screen_x`, `screen_direction` at head and tail, and `eyeline` for each side of a shot/reverse-shot pair.
4. Annotate what must match: `action` phase, `props`, `wardrobe`, `lighting`, `time_of_day` and `sound`.
5. Declare covers you already built, such as a `neutral_shot` or `cutaway`, on the shot that follows them.
6. Run the analysis, read the component breakdown rather than only the risk number, then fix in the order of the numbered treatments: axis and direction first, eyeline, action, then props, light and sound.
7. Re-run, then watch every flagged cut at normal speed in context before accepting or overriding a verdict.

## Input contract

The request is a JSON object with `intent`, an optional `frame` object (`fps`, `width`, `height`; 25 fps is assumed and warned about when absent) and at least two chronological, non-overlapping `shots`. Each shot needs a unique `id`, `start` and `end` in seconds with `end > start`; `scene_id` defaults to `scene-1`.

Optional per-shot fields: `shot_size` (`extreme_wide` to `extreme_close`, seven steps), `subject_id`, `axis_side` (`A` or `B`), `camera_angle_deg` (0 to 360 around the subject), `screen_x` (0 to 1), `screen_direction.head` and `.tail` (`left`, `right`, `toward`, `away`, `static`), `eyeline` (`direction` of `left`, `right`, `up`, `down`, `camera` and `elevation_deg` from -90 to 90), `reverse_shot` (true on the incoming shot of a pair), `action` (`id`, `phase_start` and `phase_end` from 0 to 1, optional `duration_s`), `props` and `wardrobe` (item to state), `critical_props`, `lighting` (`color_temp_k`, `key_azimuth_deg`, `exposure_ev`), `time_of_day`, `sound` (`room_tone_db`, `ambience_id`, `music_id`), `covers` (`neutral_shot`, `camera_move`, `cutaway`, `sound_bridge`, `time_transition`) and `annotation_confidence` from 0 to 1.

Missing data is never treated as zero: that component is dropped from the average and lowers confidence. Unknown keys, booleans or text where numbers belong, overlapping shots and duplicate ids are rejected with an `InputError` naming the field. The shared Timeline `start_seconds`/`end_seconds` aliases are accepted.

## Executable implementation

The standard-library package `continuity_editing` (Python 3.10+, plus `omniedit-common` for the shared timeline aliases) runs from `video-editing/continuity-editing`:

```bash
python -m continuity_editing templates/continuity-analysis.json --format markdown
python -m continuity_editing request.json --profile-name action_sequence --fail-on needs_treatment
```

Exit status is 0 on success, 1 when `--fail-on` finds a cut at that verdict or worse, and 2 for invalid input. In Python, `continuity_editing.analyze(data, profile)` returns the report and `continuity_editing.markdown_report(report)` renders it. Profiles `dialogue_scene`, `action_sequence` and `loose_documentary` live in `config/continuity-profiles.json`; every threshold below can be changed there.

### Scoring and confidence

Risk is the weighted mean, 0 to 100, of the eleven components that are measurable for the cut: `axis` 0.18, `eyeline` 0.16, `action_match` 0.14, `screen_direction` 0.12, `angle_size_rule` 0.08, `props` 0.06, `wardrobe` 0.06, `lighting` 0.06, `sound` 0.06, `position` 0.04 and `time_of_day` 0.04. Verdicts: below 25 `clean`, 25 to 45 `acceptable`, 45 to 75 `needs_treatment`, 75 or more `reject`. Two rules override the average: any single component of 0.6 or more forces `needs_treatment`, and an axis crossing together with a reversed screen direction, both at 0.9 or more after covers, forces `reject`. A change of `scene_id` is `scene_change` and is not scored.

- `axis` is 1.0 when the two shots sit on opposite sides of the line; a `neutral_shot` or `camera_move` cover scales it to 0.10 and a `cutaway` to 0.30.
- `screen_direction` is 1.0 for a left/right reversal of one subject and 0.5 for toward/away.
- `eyeline` applies to reverse shots: two looks in the same screen direction score 1.0, and a height difference above 5 degrees ramps to 25 degrees at 0.8.
- `action_match` compares the incoming `phase_start` with the outgoing `phase_end`: a skipped slice ramps from 5 percent to full at 30 percent, a repeated slice to full at 20 percent.
- `angle_size_rule` is the shortfall from a 30 degree angle change at the same size, halved at one size step and zero from two steps.
- `props` and `wardrobe` count 0.5 per changed item and 1.0 for a critical one, capped at 1.0; `lighting` takes the worst of colour temperature (200 K free, full at 1500 K), exposure (0.3 EV to 1.5 EV) and key direction (15 to 75 degrees).
- `sound` takes the worst of the room-tone step (2 dB free, full at 10 dB), an `ambience_id` change (1.0) and a `music_id` change (0.6).
- Confidence is the share of weight with data times the lower annotation confidence; below 0.25 the verdict is `insufficient_annotation`.

Treatments are numbered fixes with parameters: `insert_neutral_shot` (1.5 s), `use_same_side_coverage`, `mirror_incoming_shot`, `reframe_vertical` (0.4 percent of frame height per degree, capped at 6), `restore_skipped_action` or `trim_repeated_action` (phase gap times `duration_s`), `change_angle_or_size`, `reframe_horizontal`, `use_alternate_take`, `cover_with_cutaway` (1.2 s), `match_grade`, `bridge_sound` (120 ms crossfade, 400 ms for a large room-tone or ambience change) and `insert_time_transition` (0.75 s). The scene check reports a missing establishing shot, more than one uncovered axis crossing and more than 30 percent of cuts needing treatment.

## Editorial review and safeguards

Read the verdict as a ranking aid. A `clean` cut can still be wrong for the story, and a flagged cut can be right when the performance carries it. Override only after watching the cut at 1x speed.

- Fails when `axis_side` was annotated before a mirror was applied: annotate the delivered frame.
- Fails when one `subject_id` is reused for two people; direction and eyeline are then compared across different characters.
- A mirror flip reverses text, logos, ring hands and hair partings. Treat `mirror_incoming_shot` as the last option and check every one of them.
- Grading fixes colour temperature and exposure but not a moved key light; prefer another take for that.
- Declare a cover only when it exists in the timeline. A declared cutaway lowers the scores by design, so a false cover hides a real break.
- Deliberate breaks in `montage` or `action` intent are down-weighted, not ignored; keep the verdict for review.

## Limitations

The analysis depends on the annotator, so a wrong `axis_side` or `eyeline` gives a confident wrong answer. It cannot see the picture, judge acting, or know that a character legitimately changed clothes. Numeric defaults are practitioner heuristics for scripted coverage, not standards or measured audience responses; calibrate them with `references/calibration.md`.

## Python package installation

```bash
python -m pip install -e ../../common
python -m pip install -e .
python -m pytest tests -q
```

The distribution is `continuity-editing` and the import package is `continuity_editing`.
