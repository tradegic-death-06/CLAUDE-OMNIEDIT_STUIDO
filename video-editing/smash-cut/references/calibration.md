# Calibration

The shipped weights and thresholds are starting points. To make them yours:

1. Pick 15 to 30 smash cuts from finished work you consider successful and the same number of ordinary cuts from the same projects.
2. Annotate both groups with the same vocabulary and run `balanced`.
3. Compare score and `dominant_component`. Successful cuts should sit above the ordinary ones. If they do not, look at which component the ordinary cuts score high on.
4. Move the threshold to the point that separates your two groups, and raise the weight of the components your successful cuts share. Keep the six weights summing to a positive number.
5. Save the result as your own profile file and pass it with `--profile`.
6. Re-test on cuts you did not use for tuning.

Treat a small sample as a hint, not as proof. The per-minute and spacing guides (`max_strong_per_minute`, `min_strong_gap_seconds`) are best tuned by watching the finished piece: if the second shock already feels expected, lengthen the spacing.

Do not tune toward "more strong candidates". A profile in which everything is strong has stopped saying anything.
