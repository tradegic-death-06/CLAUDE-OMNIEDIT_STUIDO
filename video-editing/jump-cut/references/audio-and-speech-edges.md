# Audio: edges, pauses and fades

## What to measure at each edge

| Field | Meaning | How to get it with FFmpeg |
|---|---|---|
| `level_db` | RMS level of 100 to 250 ms next to the cut | `ffmpeg -ss T -t 0.25 -i in.wav -af volumedetect -f null -` and read `mean_volume` |
| `room_tone_db` | noise floor next to the cut | same command on the quietest 0.2 s on that side |
| `silence_s` | silence touching the cut | `-af silencedetect=noise=-40dB:d=0.08` and read `silence_start` / `silence_end` |
| `state` | `pause`, `breath`, `word_boundary`, `mid_word`, `music`, `noise` | from a transcript with word times, or by ear |

`noise` means a non-speech event is in progress at the cut (cough, door, chair).

## Why the numbers are what they are

- **3 dB** level or room-tone step is the free zone. Above it the step grows toward fully audible at 15 dB (level) or 12 dB (room tone).
- **Pause range 0.12 to 0.6 s, target 0.25 s.** Below 0.12 s speech sounds clipped; above 0.6 s the pause was not tightened. `interview` widens this to 0.2 to 0.8 s, `vlog_fast` narrows it to 0.06 to 0.4 s.
- **Crossfade 10 ms** removes a click when both edges match. **80 ms** hides a room-tone step. These are starting values for a cut with matching levels; lengthen them if the step is audible.

FFmpeg crossfade of two cut-point files with 10 ms overlap:

```
ffmpeg -i tail.wav -i head.wav -filter_complex "acrossfade=d=0.01:c1=tri:c2=tri" out.wav
```

`acrossfade` consumes the overlap from both inputs, so each side needs a handle of at least the fade length.

## Audio lead (J-cut) as a bridge

Letting the incoming voice start 150 ms before the picture cut gives the ear a continuous thread across the visual skip. It needs 0.15 s of handle before `source_in` on the incoming segment. It is offered only when the picture pops and the head edge is a pause, breath or word boundary; it cannot repair a mid-word cut.

## Cutting inside speech

A `word_boundary` edge (no pause on either side) scores 0.25 because the rhythm becomes breathless; `breath` scores 0.30; `mid_word` is a hard failure. Move the edit to the nearest silent point and annotate again.
