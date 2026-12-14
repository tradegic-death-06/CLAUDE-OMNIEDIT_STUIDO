# Technical QC notes

**Variable frame rate (VFR).** Phones and screen recorders often store timestamps instead of a fixed rate. The tool flags a clip when the average and nominal frame rates differ by more than 1% (`vfr_tolerance`), a heuristic that catches typical phone footage but can miss mild VFR. Cutting VFR in some NLEs drifts audio sync; conform to constant frame rate first.

**Display rotation.** Vertical phone clips are often stored landscape with a rotation tag. Players and NLEs differ in honouring it.

**Odd dimensions.** 4:2:0 subsampling halves chroma, so H.264 encoders such as libx264 refuse odd widths and heights.

**Interlacing and pixel aspect.** Interlaced or non-square-pixel sources look wrong on progressive square-pixel delivery unless deinterlaced or scaled.

**Colour tags.** Range, matrix, primaries and transfer tell a player how to interpret pixels. Untagged files are guessed, often as BT.709 limited range.

**Sample rate.** Video delivery usually uses 48 kHz. Mixed 44.1 and 48 kHz sources are resampled by the NLE; check sync on long clips.

**Image sequences.** A missing frame in `frame_0001..0100` becomes a visible hole or a failed render. The tool lists up to 50 missing numbers per sequence.

The presets are working practice for common web deliveries. They are not platform specifications; confirm against the brief or the platform's current upload guide.
