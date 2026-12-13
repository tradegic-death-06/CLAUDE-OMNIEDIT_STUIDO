# Calibrating the scoring

Every number in `cutting_on_action/scoring.py` is a heuristic default.

| Constant | Default | Raise it when |
|---|---|---|
| `DIRECTION_FREE_DEG` | 20 | slight turns across the cut are being flagged |
| `DIRECTION_FULL_DEG` | 90 | you want reversals only |
| `VELOCITY_FREE` / `VELOCITY_FULL` | 0.15 / 0.60 | camera and take speed differences are normal in your footage |
| `POSITION_SCALE` | 0.35 | the subject legitimately moves across the frame between angles |
| `min_room_s` (option) | 0.5 | short shots are acceptable, or lower for fast cutting |
| `ANGLE_RULE_DEG` | 30 | same-lens multi-camera footage needs a wider change |
| `STRONG_AT` / `WORKABLE_AT` | 80 / 60 | verdicts disagree with your own judgement |

## Procedure

1. Annotate 20 cuts you consider seamless and 20 you consider visible, from the same kind of footage.
2. Run the analysis and compare the grade with your own judgement.
3. Look at the components of the cuts that disagree, change one constant, re-run, and keep the change only if it fixes more than it breaks.
4. Keep the weights summing to 1.

Confidence is the share of weight with data. It does not measure the accuracy of the annotations.
