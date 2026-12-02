# Diagnostics, provenance and data contract

## Why provenance is required

A timeline can show that audio overlaps a picture cut, but overlap alone cannot tell whether the audio belongs to the incoming or outgoing scene. The input therefore requires explicit provenance for classification.

- `source_shot_id` is the precise option and is preferred for dialogue/reaction edits within the same scene.
- `source_scene_id` can be used when the adjacent picture clips have different, explicit `scene_id` values.
- Scene-level provenance is ambiguous when both picture clips belong to the same scene. The engine will not use it to decide J or L.
- Missing provenance leaves the overlap as an other-source bridge, not an inferred split edit.

## Timebase

Every timestamp is in sequence-relative seconds. Picture and audio positions must share the same zero point and timeline timebase. Do not mix source-media timecode with sequence time. When frame rate is supplied, frame counts are rounded from measured durations and are supplementary; decimal-second values remain authoritative.

## Picture lane

The engine models one chronological picture lane with no overlapping picture clips. A gap between adjacent clips is accepted as input but means there is no single contiguous hard-cut boundary to classify. Dissolves and picture overlaps need a dedicated transition model and are intentionally skipped.

## Audio placement and handles

Audio segment start/end values describe its placement on the sequence timeline. `available_preroll_seconds` and `available_postroll_seconds` are declared amounts of source media available for extending the clip. The engine compares the J lead or L lag against those values only when supplied. Unknown handle availability remains unknown.

## Diagnostics

The engine reports timing and metadata conditions, including very short or long bridges, insufficient declared handles, prelaps that stop at the picture cut, non-contiguous picture boundaries, un-attributed sound bridges and overlapping dialogue from both sides.

No finding proves that an edit is wrong. A long L-cut may be intentional; a short J-cut may be effective; an un-attributed music bridge may be entirely appropriate. Listen and watch in context.
