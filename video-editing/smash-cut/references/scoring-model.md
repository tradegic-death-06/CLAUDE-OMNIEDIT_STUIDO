# Scoring model

All numbers here are working heuristics chosen to be easy to reason about. They are not standards and not audience-response probabilities.

## Components (0 to 1, or none)

| Component | Inputs | Rule |
| --- | --- | --- |
| tonal | `mood`, `tone`, `context` | 1 minus word overlap, averaged over fields both shots have |
| visual | `shot_scale`, `framing`, `colour`, `composition`, `visual_motif`, `brightness`, `visual_density` | Scale steps over 3, brightness change over 0.6, density change over 0.6, others word distance; value is 0.5 times the mean plus 0.5 times the largest signal |
| audio | `sound_state`, `loudness_db`, `audio_intensity`, `audio_motif`, `pause_before` | Silence boundary 0.85, loudness change over 24 dB, intensity change over 10, pause over 2 s, other state change at most 0.65, motif change at most 0.5; the largest signal wins |
| pacing | shot durations, `energy`, `rhythm_rate` | The largest of: log ratio of durations over ln 6, energy difference over 10, `rhythm_rate` difference over 4, `rhythm_pattern` change at most 0.5 |
| emotion | `emotion` | Distance on valence and arousal over 1.2, so near emotions (anger and fear) score lower than far ones (calm and surprise) |
| narrative | `narrative_function`, `intended_impact` | Setup to impact 1.0, other change of function 0.5, a changed `intended_impact` at least 0.5 |

A component is none when the two shots do not both carry any of its fields. None is excluded from the score and from coverage. Duration is always known, so pacing always has a value.

## Aggregate

`score = 100 * sum(weight_i * value_i) / sum(weight_i)` over present components. `coverage` is the present weight share. `confidence = coverage * min(annotation_confidence)` with an absent annotation confidence treated as 1.

## Verdicts

| Verdict | Condition |
| --- | --- |
| insufficient_annotation | confidence below 0.25 |
| strong_candidate | score at or above the profile threshold |
| moderate_candidate | score at or above threshold times `moderate_ratio` (0.65 by default) |
| weak_candidate | everything else |

Profiles move the threshold (balanced 55, comedy 48, drama 58, trailer 52) and the weights. The same pair can be strong under comedy and moderate under drama.

## Why a renormalised mean

If missing fields counted as zero, a well-annotated cut would always beat a well-chosen but sparsely annotated one, and the score would reward the amount of annotation instead of the cut. Renormalising scores only what is known and lets confidence carry the uncertainty.

## Known weaknesses

Word overlap treats "calm" and "serene" as different. Annotators should use a small shared vocabulary. Emotion coordinates are approximations from the circumplex idea. The tool cannot see that two different-sounding labels mean the same thing.
