# Performance and Reaction Timing

## Performance has its own rhythm

Actors and real participants create timing through speech, breath, listening, gesture, movement, hesitation and shifts of attention. Editing can refine this rhythm, but mechanical tightening can damage a performance. The pauses before and after words may carry intention and interpretation, not merely unused time.

## Annotation types

The timeline accepts pause, reaction, gesture, line_end, emphasis, breath, dialogue_start, dialogue_end, overlap and other.

Each marker uses sequence-relative seconds and may include duration_seconds, speaker_id, shot_id and a note. Project-level and shot-level annotations are accepted. The analysis reports marker proximity to cuts and cuts that fall inside annotated events.

## Dialogue editing workflow

Before tightening dialogue, identify:
1. the complete thought and its factual or dramatic meaning;
2. the speaker's delivery and intended emphasis;
3. the listener's response and the point of view of the scene;
4. pauses, breaths, interruptions and overlaps that affect meaning;
5. whether the audience needs to see the listener while hearing the speaker;
6. whether the proposed edit changes certainty, intent, chronology or apparent reaction.

Compare the full exchange, not isolated waveform fragments. Preserve source references and flag edits that could misrepresent factual testimony or documentary context.

## Reaction timing

A reaction may carry the dramatic information of a scene even when another person is speaking. Consider whether picture should remain on the speaker, move to the listener before the line ends, or hold after the line. There is no universal frame offset: the decision depends on performance, point of view, sound continuity and intended audience understanding.

## Marker accuracy and limits

Markers are only as reliable as their annotations. Keep the timebase consistent with the sequence; do not mix source timecode and sequence-relative seconds. Duration annotations should represent the event span intended for review, not an assumed objective truth.

The toolkit does not transcribe dialogue, diarize speakers, infer emotion, identify breaths or determine whether a pause is meaningful. A cut inside an event is a prompt to review, not proof of an error.
