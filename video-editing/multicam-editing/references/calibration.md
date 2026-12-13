# Calibrating profiles

Every threshold in `config/multicam-profiles.json` is a default, not a standard. Calibrate before trusting a verdict for a new genre.

## Procedure

1. Pick 20 cuts from finished multicam work you consider good and 20 you consider flawed, from the same genre.
2. Annotate them with the fields the skill needs and run the analysis.
3. Read the `components` of the flawed cuts that scored `clean` and of the good cuts that scored `needs_treatment`.
4. Change one field at a time, re-run, and keep a change only if it moves more misjudged cuts than it breaks.
5. Save the result as a new profile; never edit `interview_panel`, because a test requires it to match the built-in default.

## Which field moves which verdict

| Symptom | Field to change |
|---|---|
| Lip sync errors you can see pass | lower `sync.tolerance_ms` (default 40) |
| Wide shots with sync errors are flagged | raise `sync.wide_factor` (default 2) |
| Reaction shots are flagged as wrong speaker | raise `speaker.reaction_s` (default 2.5) |
| Speaker changes always show late in loose chat | raise `speaker.lag_tolerance_s` (default 0.5) |
| Fast music cutting is flagged as flashes | lower `hold.min_hold_s` (default 1.5) or use `live_music` |
| Warm and cool cameras are intercut on purpose | raise `color.temp_tolerance_k` (default 150) |
| Room tone steps pass unnoticed | lower `audio.tone_tolerance_db` (default 2) |
| Single issues hide in the average | lower `thresholds.component_treat_at` (default 0.6) |
| Everything is `needs_treatment` | raise `thresholds.treat_at` (default 45) |

Weights must name all nine components; they are relative, so only their ratios matter.

## Confidence

`confidence` is the share of applicable weight that had data times the lower annotation confidence. It does not measure the accuracy of the annotations. Below 0.25 the verdict is `insufficient_annotation` rather than a guess.
