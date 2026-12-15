# Annotation guide

Annotate what you can verify by watching and listening. Leave the rest out: a missing field is honest, a guessed one is noise.

## Use a small shared vocabulary

The text comparisons are word based. If one shot says `mood: "calm"` and the next says `mood: "serene"`, the tool sees a full change. Pick a short list for the project (calm, tense, chaotic, playful, solemn, eerie) and keep to it. Multi-word values such as `empty_room` and `crowded_room` share the word "room" and score a partial change.

## Fields that carry the most weight

- **Sound state.** Mark real silence as `silence`. Room tone or a quiet bed is `ambience`, not silence, and the cut will correctly score lower.
- **Loudness.** One convention for the whole project (for example short-term LUFS at the cut). Do not mix peak and loudness values.
- **Emotion.** The emotion the audience should feel at the end of that shot, not the character's label.
- **Narrative function.** `setup`, `build`, `anticipation` before; `reversal`, `payoff`, `punchline`, `reveal`, `shock` after.
- **Shot scale.** Wide, medium, close_up and the steps between them; the step count is measured.

## Confidence

Set `annotation_confidence` below 1 when you are unsure of the labels. The lower of the two shots multiplies the confidence, so a doubtful annotation lowers the result honestly.

## Gaps

If your shots do not touch (cutaways removed, dissolves, missing handles), the gap is reported. The cut time is the end of the outgoing shot, so confirm the real edit point.
