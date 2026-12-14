---
name: match-cut
version: 2.0.0
description: Compare adjacent shots for annotated graphic, compositional, action, subject, eyeline, colour, conceptual and audio correspondence; flags critical mismatches an average would hide and returns reframe, grade, flip and phase adjustments.
---

# Match Cut

<!-- import_package: match_cut -->

## Purpose

A match cut joins two shots through something they share: a shape, a position and size on screen, a phase of movement, a gaze, a palette, an idea or a sound. The viewer feels the link, so the cut carries meaning or hides itself. The craft is knowing which correspondence you are building and making it exact: a wheel that becomes a clock only works if the circle lands in the same place at the same size at the same moment.

This skill scores every adjacent boundary on nine annotated dimensions, names the kind of match it found (continuity, graphic or conceptual), refuses to let a good average hide a failed critical dimension, and returns concrete adjustments to the incoming shot. It analyses annotations, not footage. It does not choose the shots, grade, retime or build the transition, and a match can be intentionally disruptive, so a high score is not automatically better.

## Editorial workflow

1. Order the shots exactly as edited. Each adjacent pair is one boundary.
2. Annotate only what you have verified: shape tags, normalised `center` and `scale`, `framing`, `dominant_colours`, `action_phase`, `motion_vector`, `eyeline_vector` and `eyeline_target`, `subject_ids`, `semantic_tags` and `audio_motifs`. Leave a field out rather than guess.
3. Mark `intentional_contrast` on a shot that is meant to clash and note why.
4. Choose a profile: `balanced`, `strict_continuity` (action, direction and eyeline are critical), `expressive_match` (graphic is critical), `audio_led` (audio is critical) or your own.
5. Read the `verdict`, then the dimensions, then `critical_failures`. Do not select a cut from the aggregate alone.
6. Apply the `adjustments`: reframe the incoming shot, grade it toward the outgoing palette, slip its action phase, or flip it if nothing in frame breaks.
7. Check action frame by frame, then eyeline geography, screen direction and the 180 degree axis in playback. Audition the sound in context.

## Input contract

Top level: a non-empty `title`, at least two ordered `shots` (at most 2000), optional `context` and `frame_rate` (above 0, at most 240). Unknown keys are rejected. Each shot needs a unique `id`; optional `label`, `time_seconds` (non-negative and ordered), `intentional_contrast` (true or false) and `features`. Shared-timeline shots with `start` and `end` are adapted automatically.

Features: `shape_tags`, `subject_ids`, `semantic_tags` and `audio_motifs` (lists of up to 64 non-empty strings); `center` (two numbers from 0 to 1); `scale` and `action_phase` (0 to 1); `composition` (names mapped to 0 to 1); `dominant_colours` (up to 64 `#RRGGBB` values); `motion_vector` and `eyeline_vector` (finite pairs); `eyeline_target` and `framing` (labels; `wide`, `medium`, `close_up` and the other sizes are ordered, so a step between them is measured). Every violation is reported in one error, not only the first. Unknown data is omitted, never counted as a mismatch.

## Executable implementation

The standard-library package (import `match_cut`; run as `scripts` from the skill directory) needs Python 3.10+ and `omniedit-common` for the CLI helpers.

```bash
python -m scripts.report_engine templates/match-cut-analysis.json --format markdown
python -m scripts.report_engine templates/match-cut-analysis.json --profile strict_continuity --fail-on critical
python -m pytest tests -q
```

`--settings` is optional and merged over the built-in defaults. Exit status: 0 success, 1 when `--fail-on` (`weak` or `critical`) triggers, 2 for invalid input. In Python: `analyze_sequence(sequence, settings, profile_name)`.

### Scoring and confidence

Each dimension scores 0 to 1 and has a status, evidence and reason code:

- `graphic`, `subject`, `conceptual`, `audio`: Jaccard overlap of the tag sets.
- `composition`: mean of the centre match (1 within 5 percent of the frame width, 0 from 35 percent), the scale match (0 once the scales differ by 0.35), the framing step (a third off per shot-size step, 0 from three steps) and shared descriptors.
- `action`: phase closeness (0 at a phase difference of 0.25).
- `direction` and the eyeline vector: the angle between vectors, 1 within 15 degrees and 0 from 135 degrees, so a 90 degree turn is no longer half a match. Vector length does not matter. `eyeline` also compares targets.
- `colour`: CIELAB palette distance averaged over both directions, 1 under a difference of 5 and 0 from 50.

The aggregate is the weighted mean of the available dimensions, so missing data never counts as a mismatch. Confidence is the available weight over the total profile weight. Verdicts: `insufficient_evidence` below confidence 0.35; `critical_mismatch` when a profile's critical dimension scores below 0.3; otherwise `strong_match` at 0.78 or more, `workable` from 0.45 and `weak_match` below. A weak or critical verdict on a shot marked `intentional_contrast` becomes `contrast_by_design`. `match_kind` is the group (continuity: action, direction, eyeline, subject; graphic: graphic, composition, colour; conceptual: conceptual, audio) with the most weight in dimensions scoring 0.75 or more.

Diagnostics: `LOW_EVIDENCE_COVERAGE`, `WEAK_MATCH`, `STRONG_MATCH`, `CRITICAL_MISMATCH`, `ACTION_PHASE_MISMATCH`, `DIRECTION_REVERSAL`, `EYELINE_TARGET_CHANGE`, `SUBJECT_ID_CHANGE`, `SHORT_OUTGOING_SHOT` (under 1 s between the two `time_seconds`), `INTENTIONAL_CONTRAST` and `MISSING_FEATURES`.

Adjustments: `reframe_incoming` (position offset when the centres differ by more than 0.05 and a scale factor when the sizes differ by more than 10 percent, with a resolution warning above 1.25), `grade_incoming_toward_outgoing` (the palette difference), `flip_incoming_horizontally` (motion reversed by 135 degrees or more) and `slip_incoming_action_phase` (the phase difference).

## Editorial review and safeguards

- Never accept an aggregate over a failed critical dimension; that is why profiles name critical dimensions.
- A graphic match across different subjects is normal; `SUBJECT_ID_CHANGE` is information, not a fault.
- Flipping reverses text, logos and geography. Flip only after checking the frame.
- Audio motif overlap is not a sound bridge; audition it. It is also not a J or L cut.
- Conceptual and symbolic links come from the annotator, never from the tool. Do not infer meaning from labels.
- A match that is accurate but sits on a 0.6 s shot is not read by the viewer; hold the outgoing shot about 1 s.

## Limitations

No footage or audio is decoded. Score quality is annotation quality. The tool cannot judge screen geography, the axis, performance timing, lens distortion, motion blur, colour management, sound perspective or the surrounding sequence. The numeric limits (5 and 35 percent, 15 and 135 degrees, colour difference 5 and 50, 0.3 and 0.75 and the weights) are working practice and CIE76 geometry, not standards for editorial quality. Calibrate with `references/scoring-model.md`.

## Python package installation

Distribution: `match-cut`; import package: `match_cut`. From this skill directory install the repository's shared foundation first with `python -m pip install -e ../../common`, then this skill with `python -m pip install -e .`.
