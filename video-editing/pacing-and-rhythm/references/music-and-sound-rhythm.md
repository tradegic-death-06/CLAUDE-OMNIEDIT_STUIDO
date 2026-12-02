# Music and Sound Rhythm

## Separate musical time dimensions

Pulse, tempo, meter, beat subdivision and rhythm describe related but distinct aspects of musical timing. Tempo describes the rate of the pulse; meter groups beats into recurring units; subdivisions divide beats into smaller positions. Accent structure and larger phrase may matter more to an edit than the nearest beat alone.

A beat grid is a reference, not an instruction. Cuts ahead of, behind or between beats can create anticipation, syncopation, resistance or a more natural relationship to action.

## Supported metadata model

The analysis accepts either one constant tempo or a piecewise tempo map.

Constant-tempo example:

~~~json
{"bpm":96,"offset_seconds":0,"beats_per_bar":4,"alignment_tolerance_ms":40}
~~~

Tempo-map example:

~~~json
{
  "tempo_map": [
    {"start_seconds":0,"end_seconds":16,"bpm":96,"offset_seconds":0},
    {"start_seconds":16,"end_seconds":32,"bpm":108,"offset_seconds":16}
  ],
  "meter":{"beats_per_bar":4,"unit":4},
  "subdivision":2
}
~~~

Each segment's offset is the local beat-grid anchor. Confirm the anchor against the exact music edit, particularly at tempo changes. Segments must not overlap. The implementation uses piecewise constant tempo within each segment; it does not model continuous tempo curves.

Supported subdivisions per beat are 1, 2, 3, 4, 6 and 8. They represent equal divisions for grid comparison, not a complete model of swing or expressive performance.

## Accents and phrases

Accents are supplied event timestamps. Phrase annotations provide start/end boundaries and optional labels or functions. These annotations may describe a pickup, build, cadence, drop, transition or release, but the engine does not infer those events from audio.

Use phrase boundaries to ask whether a visual or narrative turn aligns with the larger musical shape. Do not treat proximity as proof of synchronization quality.

## Sound-led editing

Picture rhythm should be evaluated alongside dialogue, ambience, effects and music. A J-cut introduces the next scene's sound before its picture; an L-cut lets current scene sound continue over the next picture. Such overlaps can create anticipation or continuity, but can also confuse time or location if the relationship is unclear.

Dialogue rhythm is shaped by breaths, turn-taking, pauses, emphasis and the audience's need to process information. Avoid trimming gaps mechanically. Listen to the complete exchange and preserve meaning.

## Practical workflow

1. Confirm the exact music version, tempo, meter, offset and any tempo changes.
2. Mark important accents and phrase boundaries manually.
3. Place picture cuts against action, performance and story events.
4. Compare on-grid, ahead-of-grid, behind-grid and phrase-boundary alternatives.
5. Check dialogue intelligibility, ambience continuity and sound bridges.
6. Rewatch and listen without relying on marker lines alone.

## Technical boundaries

The tool does not inspect audio, detect beats, estimate BPM, verify the tempo map, detect musical accents or infer phrasing. Tempo changes, swing, rubato, syncopation, polymeter and expressive microtiming require listening and human annotation.
