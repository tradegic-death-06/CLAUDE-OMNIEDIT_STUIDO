# Picture: reframing and covering a jump

## Punch-in arithmetic

A digital punch-in of factor `f` multiplies the subject height by `f`. The skill picks the smallest configured step (`punch_in_steps`, default 1.10, 1.15, 1.20, 1.25) for which the larger-over-smaller subject height ratio reaches `1 + min_scale_change` (default 1.15).

Headroom before the picture is upscaled:

```
max_punch_in = min(source_width / delivery_width, source_height / delivery_height)
```

A 3840x2160 source delivered at 1920x1080 allows 2.0x. A 1920x1080 source allows 1.0x, so every punch-in softens the picture. The report sets `upscales_source` when `applied_scale x factor` exceeds this limit, and `crops_subject` when the subject height after the step would exceed `max_subject_height` (default 1.0 of the frame).

FFmpeg form of a 120 percent punch-in centred on the subject at 1080p:

```
scale=iw*1.2:ih*1.2,crop=1920:1080:(iw-1920)/2:(ih-1080)/2
```

Move the crop window with `cx`, `cy` so the head keeps its headroom.

## Choosing which segment to enlarge

Enlarge the segment whose subject is already larger: that widens the ratio fastest. Alternate which side gets the punch-in so that a long monologue does not zoom in and out in a fixed pattern; `mechanical_alternation` flags four strict reversals.

## Covers

| Cover | Hides | Does not hide |
|---|---|---|
| `cutaway`, `overlay` | picture pop, motion mismatch | audio step, mid-word cut |
| `transition` (short dissolve) | most of the pop (factor 0.4) | motion, audio |
| `punch_in` | pop, once measured size change is 15 percent or more | audio |
| `audio_bridge` | part of the audio step and speech edge | picture |

The engine reduces components by these factors and reports both the raw and the adjusted values, so the effect of a cover is visible.

## NLE morph and optical-flow bridges

Some editors offer an automatic smoothing of jump cuts. Use only for removed time under about 1.5 s with both edges still, and inspect faces frame by frame for warping. The skill does not score them as a cover.
