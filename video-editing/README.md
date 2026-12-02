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

## Scope

This collection is dedicated to video editing. Animation material belongs in the separate [Animation collection](../animation/README.md).
