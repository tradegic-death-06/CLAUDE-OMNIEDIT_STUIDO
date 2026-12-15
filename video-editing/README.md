# Video Editing

This collection contains independent Claude skills for video-editing analysis and editorial planning. Their current Python tools primarily operate on user-supplied annotations, timelines, project metadata, and structured asset descriptions.

## Skills

| Skill | Purpose | Entry point |
|---|---|---|
| **Core Editing** | Editorial assessment, read-only media inventory, technical validation, and project-folder auditing. Optional FFprobe inspection reports technical stream metadata; it does not edit source media. | [SKILL.md](./core-editing/SKILL.md) |
| **Story Structure** | Design, analyze, and revise narrative architecture, beat maps, scene function, character change, and story progression. | [SKILL.md](./story-structure/SKILL.md) |
| **Pacing and Rhythm** | Analyze shot durations, cut intervals, section density, supplied tempo maps, and annotated performance timing. | [SKILL.md](./pacing-and-rhythm/SKILL.md) |
| **Emotional Beat Building** | Structure and review editor-defined emotional beats, intensity, progression, and transitions. It does not claim to detect private emotional states or audience response. | [SKILL.md](./emotional-beat-building/SKILL.md) |
| **J-Cut and L-Cut** | Plan and diagnose J-cuts, L-cuts, straight cuts, and other-source bridges from annotated picture/audio timing. | [SKILL.md](./j-cut-l-cut/SKILL.md) |
| **Match Cut** | Compare annotated correspondence or contrast across graphic, compositional, action, subject, eyeline, colour, conceptual, and audio dimensions. | [SKILL.md](./match-cut/SKILL.md) |
| **Smash Cut** | Score abrupt transitions on graded tonal, emotional, visual, audio, pacing and narrative contrast; ranks candidates, gives timing alternatives and warns about overuse. | [SKILL.md](./smash-cut/SKILL.md) |
| **Cutting on Action** | Rank candidate edit points using supplied action events, phase, subject identity, position, direction, and velocity. | [SKILL.md](./cutting-on-action/SKILL.md) |
| **Cutaways and B-Roll** | Plan cutaways and B-roll from A-roll and asset metadata: edit-point windows, scored candidates, an integrity gate for allegations and rights, gaps and treatments. | [SKILL.md](./cutaways-and-b-roll/SKILL.md) |
| **Jump Cut** | Score cuts made inside one camera setup for glitch risk by picture, speech, room tone, pause, motion and time gap; rank fixes with numbers and flag cadence problems, from supplied measurements. | [SKILL.md](./jump-cut/SKILL.md) |
| **Continuity Editing** | Score cuts inside a scene for axis crossings, screen-direction reversals, eyeline and action mismatches, and prop, wardrobe, light, sound and time-of-day breaks; rank fixes with numbers and flag unstable scenes, from supplied annotations. | [SKILL.md](./continuity-editing/SKILL.md) |
| **Multicam Editing** | Score angle switches in a multicamera programme for sync error and drift, wrong-speaker coverage, 30 and 180 degree breaches, eyeline, hold, camera and audio matching and footage gaps; suggest replacement angles, resync windows and grade fixes and flag late speaker changes, ping-pong and drift, from supplied annotations. | [SKILL.md](./multicam-editing/SKILL.md) |

## Scope and limitations

These skills are editorial decision-support tools, not an automated video editor. They do not collectively decode source footage, perform computer-vision or audio-understanding analysis, alter an NLE timeline, render a finished edit, or export a video. Separate local tools can probe media and render supported EDLs; see the [Media tools guide](../media/README.md) and [Render tools guide](../render/README.md). Analysis must be based on the evidence supplied to the tools and reviewed against the actual footage and sound by an editor.

## Validation

From the repository root:

```bash
python -m pip install -r requirements-dev.txt
python tools/validate_skills.py
```

Run a skill's unit tests from its own directory, for example:

```bash
cd video-editing/match-cut
python -m pytest -q tests
```

The repository-level [`skill-catalog.json`](../skill-catalog.json) is the machine-readable index of skill paths and Python package names. GitHub Actions validates the catalog against the skill directories and uses it to select and batch changed skill tests. Shared foundation changes and scheduled runs validate the full catalog.
