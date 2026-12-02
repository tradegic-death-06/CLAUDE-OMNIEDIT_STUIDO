# Video Editing

This collection contains the repository's video-editing skills and supporting reference material.

## Skills

### [Core Editing](./core-editing/README.md)

An application-independent editorial intelligence skill with an executable Python toolkit.

Core Editing includes:
- Editorial judgement across story, performance, rhythm, continuity, and audience experience.
- Media inventory with optional FFprobe stream inspection.
- Technical validation for streams, duration, dimensions, and frame rate.
- Filesystem-level project-folder auditing.
- JSON and Markdown technical reports.
- Automated tests, JSON configuration, and a report schema.

The toolkit is read-only with respect to source media. Its project audit does not parse proprietary NLE project formats. The skill uses no slash-command architecture; Claude should reason and adapt to the project rather than operate as a fixed command machine.

Entry point: [SKILL.md](./core-editing/SKILL.md). Implementation: [Python toolkit](./core-editing/scripts/core_editing.py).

### [Story Structure](./story-structure/README.md)

A narrative-development skill for designing, analyzing, and revising story architecture across fiction, documentary, interviews, education, commercial work, and short-form video.

Story Structure includes:
- Narrative architecture, central questions, and flexible structural models.
- Beat mapping, turning-point analysis, and scene-function review.
- Character goals, conflict, stakes, decisions, and change.
- Pacing diagnostics based on structured scene and beat data.
- Documentary evidence integrity and ethical representation.
- Python outline validation and JSON/Markdown reporting.
- Advanced Python diagnostics for dependency graphs, beat maps, scene-order constraints, storyline-thread coverage, and duration statistics.
- JSON schemas, format profiles, templates, and automated tests.

Entry point: [SKILL.md](./story-structure/SKILL.md). Implementation: [Python toolkit](./story-structure/scripts/).

### [Pacing and Rhythm](./pacing-and-rhythm/README.md)

An editorial timing skill for analysing and shaping shot duration, cut rhythm, sequence tempo, music alignment, and performance timing.

Pacing and Rhythm includes:
- Shot-duration, cut-interval, and section-level cut-density analysis.
- Rhythmic pattern descriptions and sequence tempo transitions.
- Constant-BPM beat-grid comparison with explicit limitations.
- Human-annotated performance-marker timing.
- Evidence-linked diagnostics and editorial alternatives.
- Python reporting, JSON schemas, profiles, templates, and automated tests.

The toolkit analyses supplied sequence-relative metadata. It does not inspect media, infer emotion, or modify an NLE timeline. Entry point: [SKILL.md](./pacing-and-rhythm/SKILL.md).

## Scope

This collection is dedicated to video editing. Animation material belongs in the separate [Animation collection](../animation/README.md).
