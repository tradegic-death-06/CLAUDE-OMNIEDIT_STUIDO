# Advanced Pacing Diagnostics

## Architecture

The pipeline separates deterministic measurement from editorial judgement.

1. timeline_engine.py validates shot metadata, derives cut events and reports gaps/overlaps.
2. rhythm_engine.py describes interval variation, repeated runs, possible alternation, clusters and local transitions.
3. tempo_engine.py measures cut density within supplied sections or fixed-duration windows.
4. music_engine.py compares cut positions with a constant beat grid or supplied piecewise tempo map, meter, subdivisions, accents and phrase annotations.
5. performance_engine.py relates human-supplied event markers and durations to cut boundaries.
6. pacing_diagnostics.py combines evidence into review findings.
7. recommendation_engine.py supplies alternatives and cautions; candidate comparison reports measurable context but does not rank creative preference.
8. report_engine.py produces a consistent JSON or Markdown report.

## Evidence hierarchy

A report can establish facts about supplied data: a shot's declared duration, a cut's timestamp, the numerical relationship to a supplied beat grid, or proximity to an annotated event. It cannot establish that a pause is meaningful, a performance is emotionally truthful, a cut is motivated, or a sequence is engaging.

Use the report to direct attention, then review actual picture and sound in context.

## Rhythm metrics

The rhythm engine reports interval statistics and heuristic pattern descriptors. Its alternating-pattern detector checks whether successive intervals switch around the median. Cluster detection identifies consecutive intervals materially below the mean. These heuristics are deliberately transparent and may produce false positives in short or irregular sequences. Treat them as prompts, not classifications of genre or intention.

## Musical timing model

A constant BPM is suitable only when the track can reasonably be represented by one tempo and offset. A tempo map uses non-overlapping segments; each segment defines its own local beat-grid anchor. Meter determines beats per bar, while subdivision determines the number of equal grid positions evaluated per beat. Accents and phrases are explicit annotations.

This model does not infer the correct tempo anchor, meter, bar phase, swing, rubato, syncopation or musical form. In a real workflow, verify the map against the exact music edit and its timebase.

## Performance and candidate cut analysis

Performance annotations can represent pauses, reactions, gestures, breaths, line boundaries, emphasis and dialogue overlap. A duration annotation allows the report to identify cuts that fall inside an event. This is useful for directing review toward dialogue continuity and listener reactions.

Candidate cut comparison records location within the supplied shot list, proximity to existing cuts, proximity to annotated events and proximity to the supplied music grid. It intentionally has no winner field or composite score. Playback remains the deciding evidence.

## Why there is no universal pace score

A single score would conceal important distinctions. High cut density may accompany a calm montage; a sustained shot can feel urgent because of movement, sound or performance. A metrically aligned cut can weaken a dramatic reaction, while an offbeat cut can create anticipation. Separate measurements are more useful than an opaque quality score.

## Reproducibility

Record the timeline export or manually prepared JSON revision; sequence frame rate and timebase; whether all event times are sequence-relative; exact music version and source of BPM, meter, tempo-map anchors, accents and phrases; source and author of performance annotations; and selected diagnostic profile/toolkit version.

## Extension discipline

Add a detector only when input evidence supports it and tests can validate it. Document required inputs, algorithm, false-positive risks, limitations and human-review boundary. Never emit confidence values that imply semantic certainty unsupported by metadata.
