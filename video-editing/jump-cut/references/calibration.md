# Calibrating profiles

Every threshold in `config/jump-cut-profiles.json` is a default, not a standard. Calibrate before trusting a verdict for a new genre.

## Procedure

1. Pick 20 cuts from finished work you consider good and 20 you consider flawed, from the same genre.
2. Annotate them with the same measurements the skill needs and run the analysis.
3. Read the `components` of the flawed cuts that scored `clean` and of the good cuts that scored `needs_treatment`.
4. Change one field at a time, re-run, and keep a change only if it moves more misjudged cuts than it breaks.
5. Save the result as a new profile; never edit `talking_head`, because a test requires it to match the built-in default.

## Which field moves which verdict

| Symptom | Field to change |
|---|---|
| Small head shifts pass but look wrong | lower `visual.pop_saturation` (default 0.06) |
| Locked-off frames score too safe | raise `visual.static_floor` (default 0.25) |
| Reframes of 12 percent already look fine | lower `visual.min_scale_change` (default 0.15) |
| Hiss steps pass | lower `audio.tone_tolerance_db` (default 3) |
| Single issues hide in the average | lower `thresholds.component_treat_at` (default 0.6) |
| Everything is `needs_treatment` | raise `thresholds.treat_at` (default 45) |

Weights must name all six components; they are relative, so only their ratios matter.

## Confidence

`confidence` is the share of weight that had data times the lower annotation confidence. It does not measure accuracy of the annotations. Below 0.25 the verdict is `insufficient_annotation` rather than a guess.
