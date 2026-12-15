---
name: smash-cut
version: 2.0.0
description: Score every adjacent cut for abrupt tonal, audio, visual, pacing, emotional and narrative contrast from annotations; separates "no data" from "no contrast", ranks candidates, and returns timing alternatives, treatments and sequence-level overuse warnings.
---

# Smash Cut

<!-- import_package: smash_cut -->

## Purpose

A smash cut gets its force from contrast: a quiet shot against a loud one, calm against chaos, a serious setup against a comic payoff, an expectation against its reversal. Speed is not the point; a fast cut between two similar shots is just a fast cut. The craft is choosing which contrast carries the cut (sound, picture, mood, performance, story), giving the audience an expectation to break, and then not using the trick so often that it stops working.

This skill scores each adjacent boundary on six contrast components, says which one is doing the work, refuses to treat missing annotations as "no contrast", and returns concrete treatments and alternative cut points. It also looks across the whole sequence for overuse and clustering. It analyses annotations, not footage. It does not choose the cut, decode media, measure loudness or judge whether the joke lands, and a high score is not automatically better.

## Editorial workflow

1. Decide the intended effect first: surprise, comic reversal, fear, relief, absurdity or emotional rupture. The profile (`balanced`, `comedy`, `drama`, `trailer`) should match it.
2. Order the shots as edited and annotate only what you have verified. Leave a field out rather than guess; a missing field lowers confidence and is left out of the score.
3. Run the analysis and read, in order: the verdict, the `dominant_component`, the component values, the diagnostics, then the findings. Do not choose a cut from the score alone.
4. Check the setup. If `SHORT_SETUP` appears, the audience may not have an expectation yet, so there is nothing to break. If `SHORT_PAYOFF` appears, hold the incoming shot longer.
5. Try the `timing_options`. Negative offsets stay inside the outgoing shot. Positive offsets need handle on the outgoing shot's tail and are flagged `needs_handle`.
6. Apply the `treatments`: room tone before silence, loudness matching, a single dominant contrast, holds.
7. Watch the cut in context at real speed and at normal listening level. Then read the sequence `findings` and thin out repeated shocks.

## Input contract

Top level: optional non-empty `project` (default "Untitled") and optional `frame_rate` (above 0, at most 1000), plus at least two `shots`. Shots must be chronological, non-overlapping and have unique non-empty `id`. A gap between shots is allowed and is reported as `GAP_BETWEEN_SHOTS`; the cut time is the end of the outgoing shot. Shots from the shared timeline contract (`start_seconds`, `end_seconds`, `time_seconds`, `tags`, `features`, `audio`) are adapted by `scripts/common_adapter.py`.

Each shot has `start` and `end` in seconds (`end` above `start`). Unknown keys are rejected, so a typo such as `loudnes_db` is an error instead of silently ignored. Problems are reported together (the first problem of every shot, up to 20), not one at a time.

| Group | Fields |
| --- | --- |
| Tonal | `mood`, `tone`, `context` (text, compared word by word) |
| Emotion | `emotion` (one of anger, fear, joy, sadness, surprise, disgust, calm, tension, humour, absurdity, seriousness, neutral), `intended_impact` |
| Visual | `shot_scale` (extreme_wide to extreme_close_up, plus aliases such as `cu`, `ws`), `framing`, `colour`, `composition`, `visual_motif`, `brightness` and `visual_density` (0 to 1) |
| Audio | `sound_state` (`silence` and its synonyms are recognised), `loudness_db`, `audio_intensity`, `audio_motif`, `pause_before` (seconds) |
| Rhythm and story | `energy`, `rhythm_rate`, `rhythm_pattern`, `narrative_function` |
| Reliability | `annotation_confidence` (0 to 1), `annotations` (object) |

`audio_intensity` and `energy` are read on a 0 to 10 scale (larger values are treated as 10); `rhythm_rate` and `pause_before` must not be negative; `scene` is accepted as a label. Numbers must be real numbers: booleans, numeric strings and NaN are rejected. Text is normalised to lowercase. Use one loudness convention (for example integrated LUFS) throughout; never mix peak, LUFS and meter readings.

## Executable implementation

Standard library only, Python 3.10 or newer. Run from the skill directory, or install the package (import `smash_cut`).

```bash
python -m scripts.smash_cut_engine templates/smash-cut-analysis.json --format markdown
python -m scripts.smash_cut_engine templates/smash-cut-analysis.json --profile-name drama --fail-on warning
python -m scripts.smash_cut_engine my-shots.json --profile my-profile.json --output report.json
python -m pytest tests -q
```

Options: `--profile-name balanced|comedy|drama|trailer`, `--profile FILE` (one profile object, overrides the name), `--profiles-config FILE` (another catalogue), `--format json|markdown`, `--output FILE`, `--fail-on none|warning`. The built-in profiles are embedded, so the CLI works from any directory. Exit status: 0 success, 1 when `--fail-on warning` and any warning exists, 2 for invalid input.

```python
from scripts.smash_cut_engine import analyze, markdown_report
report = analyze(sequence, {"smash_cut_threshold": 52, "loudness_shock_lu": 15})
print(markdown_report(report))
```

A profile given as a dict is merged over `balanced`. Weights must cover exactly the six components and sum to more than 0.

### Scoring and confidence

Each component scores 0 to 1, or is `None` when neither shot carries the needed fields.

- `tonal`: one minus the word overlap of `mood`, `tone` and `context`, averaged over the fields both shots have. "empty room" to "empty hall" is a partial change; "calm" to "chaotic" is a full one.
- `visual`: shot-scale steps (three steps, wide to close-up, is a full jump), then framing, colour, composition, motif, brightness and density. The value is half the mean and half the largest single signal, so one large discontinuity is not diluted by matching fields.
- `audio`: silence boundaries score 0.85. A loudness change scores its size over 24 dB, an intensity change over 10, an annotated pause over 2 seconds, and a change of `audio_motif` up to 0.5; the largest signal wins. Other state changes (`music_and_crowd` to `music`) are compared word by word and capped at 0.65.
- `pacing`: the largest of the shot-length ratio on a log scale (a 6 to 1 ratio is a full score), the energy difference over 10, the `rhythm_rate` difference over 4 and a change of `rhythm_pattern` up to 0.5.
- `emotion`: the distance between the two emotions on rough valence and arousal coordinates, so calm to surprise is a bigger jump than anger to fear.
- `narrative`: a setup function followed by a reversal, twist, payoff, punchline, reveal or shock scores 1.0; any other change of function 0.5; a change of `intended_impact` scores at least 0.5.

The score is the weighted mean over the components that are present, renormalised to 0 to 100. Missing data is never counted as zero contrast, so a sparsely annotated pair is not under-scored. `coverage` is the weight share that is present. `confidence` is coverage multiplied by the lowest `annotation_confidence` of the two shots (absent counts as 1). Verdicts: `insufficient_annotation` below confidence 0.25; `strong_candidate` at or above the profile threshold; `moderate_candidate` from the threshold times `moderate_ratio`; otherwise `weak_candidate`. The recommendation text uses the same profile threshold.

Diagnostics: `LOW_ANNOTATION_CONFIDENCE`, `NO_EXPLICIT_CONTRAST`, `DIFFUSE_CONTRAST` (strong, but nothing dominates), `AUDIO_SHOCK_REVIEW`, `LOUDNESS_SHOCK` (change at or above the profile limit), `VISUAL_ONLY_DISCONTINUITY`, `EMOTION_WITHOUT_NARRATIVE_CUE`, `SHORT_SETUP`, `SHORT_PAYOFF` and `GAP_BETWEEN_SHOTS`.

Sequence findings: `no_strong_candidate`, `smash_cut_overuse` (strong cuts per minute above the profile guide, judged only for 20 s or more), `strong_cuts_close`, `same_driver_repeated` (three strong cuts in a row driven by the same component) and `low_annotation_coverage`.

## Editorial review and safeguards

- A smash cut is not a J cut or an L cut. Those offset sound and picture; the two can be combined, and sound can stay continuous across a smash cut.
- Contrast needs an expectation. Without a held setup there is nothing to subvert.
- A loudness spike alone is a cheap shock and an accessibility risk. Check dialogue, hearing comfort and platform loudness limits.
- Several simultaneous contrasts feel like a jolt; one clear contrast usually reads as intent. Treat `DIFFUSE_CONTRAST` as a prompt to choose.
- Emotion labels are the annotator's judgement. The tool does not read faces or voices.
- Repeated shocks lose force. The per-minute guides are working practice, not rules.

## Limitations

No footage or audio is decoded, so score quality is annotation quality. The weights, thresholds, curves and per-minute guides are uncalibrated working heuristics, not audience-response probabilities, and the valence and arousal coordinates are rough approximations. Comedy timing, performance, language, culture and context are not judged. Calibrate against your own cuts with `references/calibration.md`.

## Python package installation

Distribution: `smash-cut`; import package: `smash_cut`. From this skill directory install the repository's shared foundation first with `python -m pip install -e ../../common`, then this skill with `python -m pip install -e .`.
