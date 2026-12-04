# OMNIEDIT STUDIO — Claude Skill Library

OMNIEDIT STUDIO is a structured library of Claude skills for video-editing workflows. The repository currently contains nine video-editing skills, a shared Python foundation, and a local media-understanding package, with schemas, example projects, tests, and editorial references where applicable.

The current tools primarily analyze **user-supplied annotations and project metadata**. They support editorial planning and decision-making; they are not yet an end-to-end media editor.

## Current skills

| Skill | Focus |
|---|---|
| [Core Editing](video-editing/core-editing/SKILL.md) | Editorial assessment, read-only media inventory, technical checks, and project-folder audits. |
| [Story Structure](video-editing/story-structure/SKILL.md) | Narrative architecture, beat mapping, scene function, and story diagnostics. |
| [Pacing and Rhythm](video-editing/pacing-and-rhythm/SKILL.md) | Shot durations, cut intervals, sequence density, tempo annotations, and performance timing. |
| [Emotional Beat Building](video-editing/emotional-beat-building/SKILL.md) | Editor-defined emotional beats, intensity, progression, and transitions. |
| [J-Cut and L-Cut](video-editing/j-cut-l-cut/SKILL.md) | Picture/audio timing relationships and annotated sound bridges. |
| [Match Cut](video-editing/match-cut/SKILL.md) | Annotated graphic, compositional, action, subject, eyeline, colour, conceptual, and audio correspondence. |
| [Smash Cut](video-editing/smash-cut/SKILL.md) | Abrupt editorial transitions and annotated contrast between adjacent passages. |
| [Cutting on Action](video-editing/cutting-on-action/SKILL.md) | Candidate cut points based on annotated action phase and movement continuity. |
| [Cutaways and B-Roll](video-editing/cutaways-and-b-roll/SKILL.md) | Supporting-footage selection, relevance, continuity, coverage, and integrity checks. |

Machine-readable skill catalog: [skill-catalog.json](skill-catalog.json). Collection index: [Video Editing](video-editing/README.md). Animation material has its own [collection index](animation/README.md).

## Scope and current limitations

Do not interpret an analysis report as evidence that the software has watched or understood the source footage. Install the optional media package with `python -m pip install -e ./media` (FFmpeg/FFprobe must also be installed). Run `python -m media.annotate input.mp4 --output evidence.json`; optional OpenCV metrics require `python -m pip install -e './media[vision]'`. The new `media/` package can inspect local media with FFprobe/FFmpeg and measure candidate scene changes, audio loudness/silence/clipping/onsets, and optional sampled visual/motion metrics. These are evidence measurements, not semantic understanding. Existing skill engines still rely on supplied annotations and their own domain-specific interpretation.

The repository does **not** yet provide semantic video/audio understanding, automatic action/emotion/story interpretation, a verified edit-decision-list workflow, timeline editing, rendering/export, or control of Premiere Pro / DaVinci Resolve. Phase 2 media measurements do not imply those capabilities. Final editorial decisions require review of the actual footage and sound in an editing application.

## Use a skill in Claude

Each skill is a separate package. Create one ZIP per skill, with `SKILL.md` at the root of the ZIP.

### Claude.ai — upload a skill

From the repository root, create a ZIP for the required skill.

**macOS / Linux**

```bash
cd video-editing/core-editing
zip -r ../../core-editing.zip .
cd ../..
```

**Windows PowerShell**

```powershell
Compress-Archive -Path .\video-editing\core-editing\* -DestinationPath .\core-editing.zip -Force
```

Then open Claude's Skills settings, choose the option to create or upload a skill, and upload the ZIP. Repeat with another skill folder to install another skill. Claude plan and workspace settings may affect Skill availability.

### Claude Code — install locally

**macOS / Linux**

```bash
mkdir -p ~/.claude/skills
cp -R video-editing/core-editing ~/.claude/skills/core-editing
```

**Windows PowerShell**

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse .\video-editing\core-editing "$HOME\.claude\skills\core-editing"
```

Replace `core-editing` with the required skill folder name. Copy an updated folder again when installing a newer revision.

## Skill catalog and scalable validation

[`skill-catalog.json`](skill-catalog.json) is the machine-readable index of skill paths, Python distributions, and import-package names. The repository validator checks that the catalog, `SKILL.md` files, `pyproject.toml` metadata, and documented package names remain synchronized. Use `python tools/new_skill.py <lowercase-skill-slug>` to scaffold and register a new skill.

GitHub Actions tests changed skills on ordinary pushes when possible, tests all skills when shared foundation, tooling, or catalog files change, and performs a scheduled full run. Test jobs are automatically batched so the matrix remains below GitHub's 256-job limit. The local test runner supports parallel workers with `python tools/test_all_skills.py --workers 4`.

## Development and validation

Use Python 3.11 or newer. Install the pinned development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Validate frontmatter, folder/name consistency, test presence, JSON files, and JSON Schemas:

```bash
python tools/validate_skills.py
```

Run the complete local test suite from the repository root. The runner starts pytest separately from each skill directory so each package resolves its own imports correctly.

```bash
python tools/test_all_skills.py
```

GitHub Actions reads the machine-readable catalog, validates the repository, and tests changed skill packages in bounded matrix batches through the aggregate parallel runner. Shared foundation and tooling changes trigger all skill suites; scheduled runs test the full catalog.

## Repository structure

```text
OMNIEDIT_STUDIO/
├── .github/workflows/       # Repository-wide validation and skill test matrix
├── animation/               # Animation collection
├── common/                  # Shared Python contracts, schemas and utilities
├── tools/                   # Repository validator, scaffold and test runner
├── video-editing/           # Independently installable skill packages
├── requirements-dev.txt     # Pinned development dependencies
├── .gitignore
├── CONTRIBUTING.md
└── README.md
```

## Quality principles

- Treat measured data, supplied annotations, and editorial interpretation as separate evidence classes.
- Preserve unknown or missing information; do not infer unsupported media facts.
- Keep skill descriptions and documentation consistent with implemented code.
- Validate every skill, schema, and test suite before publication.
- Do not claim media analysis, editing, rendering, export, or NLE automation unless those capabilities are implemented and tested end to end.
