# Advanced Story Diagnostics

## Explicit dependency graph

Scenes may include a `depends_on` array containing scene identifiers that must be understood or established before the current scene. The graph utility checks missing identifiers and cycles, then produces a topological ordering when constraints are consistent.

Use dependencies carefully. They encode editorial prerequisites, not objective causation. A reveal may be presented before its context in a deliberate non-linear structure; in that case, do not encode a strict prerequisite unless the audience genuinely needs it first.

## Beat extraction

A scene may contain a nested `beats` array. The extractor flattens those records into a consistent ordered beat map, while scenes without nested beats become one scene-level beat. It preserves authored order and does not recommend a new dramatic order.

## Alternative-order validation

The order comparison tool checks whether a proposed scene sequence:
- Includes every known scene exactly once.
- References only known scene identifiers.
- Respects explicitly declared `depends_on` prerequisites.
- Respects chronological event dates only when `preserve_chronology` is explicitly true.

This is a constraint check, not a quality ranking. A non-linear arrangement can be valid when its audience orientation and factual implications are handled deliberately.

## Thread tracking

Add a `threads` array to each scene to record which storylines appear. Optionally provide a top-level `thread_resolutions` object. The report identifies thread coverage and declared resolution metadata; it does not assume every thread must close.

## Pacing statistics

The tool calculates duration totals, mean, median, shortest and longest scene, missing estimates, and variance from a supplied target runtime. These statistics do not measure suspense, emotional weight, attention, or artistic effectiveness. Use them to locate questions for editorial review, not to automate creative decisions.

## Example fields

```json
{
  "preserve_chronology": false,
  "scenes": [
    {
      "id": "SC04",
      "depends_on": ["SC01", "SC02"],
      "event_date": "2025-03-12",
      "threads": ["family", "investigation"],
      "beats": [
        {"id": "SC04-B01", "label": "New evidence", "duration_seconds": 22},
        {"id": "SC04-B02", "label": "Decision", "duration_seconds": 35}
      ]
    }
  ],
  "thread_resolutions": {
    "family": "The family makes its final decision."
  }
}
```
