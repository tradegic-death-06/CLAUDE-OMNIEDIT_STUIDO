# Scoring model

Per-dimension scores are bounded similarities, not aesthetic grades. The aggregate is a weighted mean over dimensions with paired evidence. Confidence is the available profile weight divided by the total profile weight, so missing features lower confidence without adding zero-valued penalties.

## Rules

| Dimension | Rule | Free / full |
|---|---|---|
| graphic, subject, conceptual, audio | Jaccard overlap of annotated tags | none |
| composition | mean of centre, scale, framing step and shared descriptors | centre 0.05 / 0.35 of frame; scale tolerance 0.35; one third off per shot size |
| action | phase closeness | 0 at a difference of 0.25 |
| direction, eyeline vector | angle between the vectors | 15 / 135 degrees |
| colour | CIE76 palette difference, mean of nearest colour both ways | 5 / 50 |

All rules are symmetric: swapping the two shots does not change a score.

## Verdicts

`insufficient_evidence` (confidence under 0.35), `critical_mismatch` (a critical dimension of the profile under 0.3), `strong_match` (0.78 or more), `workable` (0.45 or more), `weak_match`, and `contrast_by_design` when a weak or critical result lands on a shot marked `intentional_contrast`.

## Critical dimensions

A weighted mean can hide a single failed dimension. Each profile lists the dimensions that must not fail: `strict_continuity` lists action, direction and eyeline; `expressive_match` lists graphic; `audio_led` lists audio. `balanced` lists none. Add your own through a custom profile.

## Calibration

1. Annotate 20 boundaries you consider good matches and 20 you consider weak.
2. Compare the verdicts with your own judgement and read the dimensions of the disagreements.
3. Change one default (`strong_threshold`, `weak_threshold`, `critical_floor`, `numeric_tolerance`, `minimum_outgoing_s`) or one profile weight, re-run and keep the change only if it fixes more than it breaks.
4. Do not edit `config/match-cut-profiles.json` defaults without changing `DEFAULT_SETTINGS` in `scripts/profiles.py`; a test requires them to match.
