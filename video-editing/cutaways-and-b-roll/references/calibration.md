# Calibrating the scores

Weights, thresholds, hold ranges, penalty sizes and the 0.25 critical floor are working defaults chosen for ranking, not measured values. To calibrate on your own work:

1. Take 10 to 20 finished sequences whose B-roll choices you trust. Convert each segment and asset to the input format.
2. Run the planner and compare. For each window, did the editor's actual clip rank first, in the top three, or not at all?
3. If the actual clip is often missing from the candidates, loosen `minimum_score` or add synonyms before touching weights.
4. If wrong clips win, find which component made them win (see `components` in each insert) and move 0.02 to 0.05 of weight at a time, keeping the sum at 1.
5. Re-run the tests after editing `config/broll-profiles.json`; a test keeps it equal to the built-in profiles.

Hold ranges are best calibrated against your own average shot length (ASL) in the genre. Reuse gaps and uncovered-stretch limits depend on delivery format: a 30-second ad and a 50-minute documentary should not share them.
