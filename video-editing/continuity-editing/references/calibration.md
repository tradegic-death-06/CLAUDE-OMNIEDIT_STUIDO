# Calibrating profiles

Every threshold in `config/continuity-profiles.json` is a default, not a standard. Calibrate before trusting a verdict for a new genre.

## Procedure

1. Pick 20 cuts from finished work you consider good and 20 you consider flawed, from the same genre.
2. Annotate them with the same fields the skill needs and run the analysis.
3. Read the `components` of the flawed cuts that scored `clean` and of the good cuts that scored `needs_treatment`.
4. Change one field at a time, re-run, and keep a change only if it moves more misjudged cuts than it breaks.
5. Save the result as a new profile; never edit `dialogue_scene`, because a test requires it to match the built-in default.

## Which field moves which verdict

| Symptom | Field to change |
|---|---|
| Axis flips pass in fast scenes | lower `thresholds.hard_fail_at` (default 0.9) |
| Skipped action up to 20 percent looks fine | raise `rules.skip_saturation` (default 0.30) |
| Eyeline height differences are overruled | raise `rules.eyeline_elev_tolerance_deg` (default 5) |
| Warm and cool shots are intercut on purpose | raise `lighting.temp_tolerance_k` (default 200) |
| Room tone steps pass unnoticed | lower `sound.tone_tolerance_db` (default 2) |
| Single issues hide in the average | lower `thresholds.component_treat_at` (default 0.6) |
| Everything is `needs_treatment` | raise `thresholds.treat_at` (default 45) |

Weights must name all eleven components; they are relative, so only their ratios matter.

## Confidence

`confidence` is the share of weight that had data times the lower annotation confidence. It does not measure accuracy of the annotations. Below 0.25 the verdict is `insufficient_annotation` rather than a guess.
