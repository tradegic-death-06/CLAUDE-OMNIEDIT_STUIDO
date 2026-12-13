# Sync, offset and drift

Cameras and recorders run on separate clocks. Even after alignment, two sources slowly separate because each clock runs slightly fast or slow.

## Alignment methods and their usual uncertainty

| Method | How | Default uncertainty in this skill |
|---|---|---|
| `timecode` | Jam-synced or genlocked timecode | 10 ms |
| `waveform` | Cross-correlating each camera's scratch audio with the master | 20 ms |
| `clap` | Slate or hand clap found by eye and ear | 40 ms |
| `manual` | Lined up by eye on a visible action | 80 ms |

Replace the defaults with your own measurement through `uncertainty_ms` when you have one.

## Drift

Drift is a rate in parts per million. 50 ppm is 50 microseconds of error per second, which is 180 ms after an hour. The skill adds `drift_ppm` times the distance from the `reference_time_s` (the moment you aligned the angle) to the uncertainty, evaluated at whichever end of the segment is farther from the reference. If you aligned at the start of a 90 minute event and the camera drifts 40 ppm, the last half hour of that camera is about 216 ms off unless re-aligned.

## Fixing it

Align again at a point in the middle, using waveform correlation on a loud, sharp sound, and split the angle there. The skill's `resync_angle` treatment names the error in milliseconds and frames and the two check points to use.

## Why the limits differ for wide shots

Lip movement is the most sensitive cue, and it is unreadable on a wide. The skill doubles both the tolerance and the saturation limit for `wide` and `extreme_wide` angles. A fast action cut, a hand clap for example, still shows a gap on a wide, so a wide with a large error remains flagged.
