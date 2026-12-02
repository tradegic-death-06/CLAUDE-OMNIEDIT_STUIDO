# Music and Sound Rhythm

## Beat grid versus musical phrase

BPM defines a nominal beat interval: `60 / BPM` seconds per beat. A bar contains a meter-dependent number of beats. These calculations locate possible synchronization points when tempo and offset are known.

A beat grid is not complete musical analysis. Recordings may contain tempo drift, rubato, swing, syncopation, pickups, changing meter, or an incorrectly estimated offset. The bundled tool compares cut positions to a user-supplied constant-tempo grid; it does not listen to audio or detect beats.

## Levels of synchronization

- **Beat:** a local pulse point.
- **Subdivision:** a division of the beat, such as eighth or sixteenth notes.
- **Bar:** a metrical grouping of beats.
- **Phrase:** a larger musical unit whose beginning, development, cadence, or transition may matter more than a single beat.
- **Musical event:** a fill, accent, drop, sustained note, instrumentation change, or ending.

A cut on a beat can feel strong, but cuts before or after a beat can create anticipation, syncopation, resistance, or a more natural relationship to action. Compare alternatives instead of forcing all cuts onto downbeats.

## Sound-led editing

Picture rhythm should be evaluated alongside dialogue, ambience, effects, and music. A J-cut introduces the next scene's sound before its picture; an L-cut lets current scene sound continue over the next picture. These overlaps can smooth a transition, create anticipation, or connect spaces. They can also confuse time or location if used without a clear relationship.

Dialogue rhythm is shaped by breaths, turn-taking, pauses, emphasis, overlap, and the audience's need to process information. Avoid trimming breaths or gaps mechanically. Listen to the complete exchange and preserve meaning.

## Practical workflow

1. Confirm music version, tempo map, offset, meter, and tempo changes.
2. Mark major phrases and musical events manually where relevant.
3. Place picture cuts against action, performance, and story events first.
4. Compare on-beat, ahead-of-beat, behind-the-beat, and phrase-boundary alternatives.
5. Check dialogue intelligibility, ambience continuity, and sound bridges.
6. Rewatch and listen without relying on marker lines alone.

## Technical caution

The current implementation models a single constant BPM and offset. Do not represent a tempo-changing track with one BPM value and present the output as exact. Extend the model only with explicit requirements and tests.
