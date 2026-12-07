# Cadence: the sequence, not the single cut

Single cuts can all pass while the sequence reads as a tic. The cadence check looks at four things.

| Finding | Rule (default) | Why it matters |
|---|---|---|
| `cut_rate_high` | more than 30 cuts per minute | `interview` allows 18, `vlog_fast` 45 |
| `segments_too_short` | a segment under 0.6 s | too short to read the new frame |
| `unvaried_jump_run` | more than 3 consecutive same-setup cuts with under 15 percent size change and no cutaway | every cut repeats the same twitch |
| `mechanical_alternation` | 4 or more strict in/out size reversals in a row | a fixed pattern becomes visible |
| `metronomic_rhythm` | segment lengths vary by under 15 percent (5 or more segments) | cuts land on a beat unrelated to thought length |

## Fixing a run

Break an unvaried run by changing size on one cut, covering one cut with a cutaway, or merging two segments if the removed pause was short. Vary the punch-in step (1.10, then 1.20, not 1.15 each time) and hold one framing for a whole thought before changing.

## Rhythm from content

Cut where a thought ends or a breath falls, not at a fixed interval. A talking head at 4 to 8 seconds per segment usually follows sentences; if the lengths are within 15 percent of each other, check whether they were placed by a timer.

## What the numbers are not

The defaults come from common practice for talking-head video, not from audience testing. A music-driven montage legitimately cuts at a beat; use the `stylistic` profile, which lowers the metronome limit to 5 percent only because a rhythmic style is intended there.
