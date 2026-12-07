# Fundamentals: what makes a cut a jump cut

A jump cut joins two pieces of the same setup (same camera position, lens and framing) with a gap in time between them. Because the background is locked, any change in the subject (position, pose, expression, light) reads as the subject teleporting.

## Three intents, three standards

| Intent | The viewer should | A jump of 0.04 frame heights is |
|---|---|---|
| `tighten` | never notice the edit | a defect: reframe or cover it |
| `time_compress` | notice time passed, without confusion | acceptable if the speech is clean |
| `stylistic` | notice and read it as a choice | too small: commit to a bigger change |

The `stylistic` verdict `ambiguous_jump` exists because a nearly identical frame looks like an error, not a style.

## Why the same cut passes or fails

Four things decide it, in this order of cost to fix:

1. **A word cut in half** is always audible. No picture trick hides it.
2. **Frame change.** If the subject size changes by about 15 percent or more, the eye reads a new shot. If the subject shifts a few percent of the frame height at the same size, it reads as a twitch.
3. **Audio edge.** A step of more than about 3 dB in level or room tone is heard even when the picture is hidden.
4. **Time removed.** Skipping a breath is invisible; skipping 8 seconds raises the chance that the viewer notices a continuity break.

## The 30 degree rule

When two shots of the same subject come from different camera positions, the camera should move at least about 30 degrees around the subject or the shot size should change clearly; otherwise the pair behaves like a jump cut. The skill applies this only when `setup_id` values differ.

## What a clean score does not prove

Acting, eyeline, and meaning are outside the data. A cut that removes the word "not" is clean by every number here and wrong.
