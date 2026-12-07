# OMNIEDIT STUDIO — Claude Skill Library

OMNIEDIT STUDIO is a structured library of Claude skills and Python packages for editorial workflows. The repository currently contains nine video-editing skills, a shared foundation, local media-evidence analysis, and the Phase 3 Creative Brain / EDL foundation.

## Architecture and current capabilities

| Layer | Package / location | Responsibility |
|---|---|---|
| Shared contracts | `common/` — `omniedit-common` | Shot, Transition, Timeline, Report models, schemas, validation and utilities |
| Media evidence | `media/` — `omniedit-media` | Read-only FFprobe/FFmpeg measurements and optional OpenCV descriptors |
| Creative Brain | `brain/` — `omniedit-brain` | Bounded BM25 skill retrieval, EDL schema, editorial provenance and deterministic validation |
| Editorial knowledge | `video-editing/` | Nine independently installable editing skills |
| Execution / rendering | `render/` — `omniedit-render` | Deterministic FFmpeg execution for supported EDL 1.1 operations, fail-closed planning, output verification, lossless size splitting, and render evidence reports |

The implemented flow is **media evidence → skill retrieval → creative reasoning → validated EDL → deterministic render → verification evidence → human review**. Technical measurements are not semantic understanding. Creative decisions must remain grounded in the brief, actual footage, transcripts, annotations and human review. The renderer executes only documented operations and rejects unsupported instructions rather than silently ignoring them.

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

## Phase 3 — Creative Brain and EDL

Install the package with:

```bash
python -m pip install -e './brain[test]'
```

Retrieve relevant skills without loading every `SKILL.md` into model context:

```bash
omniedit-skills "documentary structure evidence and pacing" --root . --top-k 5
```

Compile a reasoning-authored editorial plan into a validated EDL, then validate it:

```bash
omniedit-plan brain/examples/documentary-plan.json --output assembly.edl.json
omniedit-edl assembly.edl.json
```

EDL 1.0 and backward-compatible EDL 1.1 record source IDs, source in/out points, timeline positions, tracks, editorial intent, rationale and evidence references. EDL 1.1 adds explicit contracts for transitions, constant speed and speed ramps, crop/zoom/position/rotation keyframes, audio gain/fades/replacement, rectangular delogo/inpaint, and text/title clips. The validator checks source references, time ranges, track overlaps and declared duration. The renderer executes supported EDL 1.1 operations and rejects unsupported tracks or media types. It does not select cuts or judge artistic quality. See [brain/README.md](brain/README.md) and the packaged [EDL JSON Schema](brain/src/omniedit_brain/schemas/edl.schema.json).

## Rendering and verification

Install the renderer with:

```bash
python -m pip install -e './render[test]'
```

Render and verify a validated EDL:

```bash
omniedit-render render assembly.edl.json --output final.mp4
omniedit-render verify final.mp4
omniedit-render evidence final.mp4 --output-dir reports/final
```

The evidence command writes JSON and Markdown verification reports plus a frame contact sheet. It measures technical properties such as duration, frame rate/count, resolution, codecs, loudness, black/silence intervals and A/V synchronization. These measurements do not establish visual quality; inspect the contact sheet and play the complete output. See [render/README.md](render/README.md) for the generated capability matrix and unsupported-feature policy.

## Phase 2 — Media evidence

Install the optional media package with `python -m pip install -e './media[test]'` (FFmpeg/FFprobe must also be installed and available on `PATH`). Run `python -m media.annotate input.mp4 --output evidence.json`; optional sampled-frame and optical-flow metrics require `python -m pip install -e './media[vision]'`.

The package measures technical stream metadata, candidate scene boundaries, windowed audio loudness/silence/clipping/onset/rough-tempo values, and optional visual/motion descriptors. It does not identify objects, people, actions, emotions, story beats, or editorial intent.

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

The skill-quality gate (`python tools/lint_skill_quality.py`) is a **minimum floor**, not a quality judge. Passing checks for structure, specificity, repetition, placeholders, and similarity does not certify correctness, originality, editorial depth, or professional quality. Human review and skill-specific tests remain necessary.

## Development and validation

Use Python 3.11 or newer. Install the pinned development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Run repository validation and tests:

```bash
python tools/validate_skills.py
python tools/test_all_skills.py
```

For a full clean-checkout acceptance pass, install the package and development dependencies first, ensure FFmpeg and `omniedit-render` are on `PATH`, and run `python tools/acceptance_check.py`. It checks repository validation, quality lint, every package's unit tests, and a generated test video through render verification and evidence reporting; it does not install dependencies.

GitHub Actions validates common, media and brain packages, checks wheel schema inclusion, and tests catalogued skill packages in bounded matrix batches.

## Repository structure

```text
OMNIEDIT_STUDIO/
├── .github/workflows/       # Repository-wide validation and skill test matrix
├── animation/               # Animation collection
├── brain/                   # Creative Brain retrieval, EDL contract and validator
├── common/                  # Shared Python contracts, schemas and utilities
├── media/                   # Local FFprobe/FFmpeg evidence analysis package
├── tools/                   # Repository validator, scaffold and test runner
├── video-editing/           # Independently installable skill packages
├── requirements-dev.txt
├── CONTRIBUTING.md
└── README.md
```

## Quality principles

- Treat measured data, supplied annotations, and editorial interpretation as separate evidence classes.
- Preserve unknown or missing information; do not infer unsupported media facts.
- Keep skill descriptions and documentation consistent with implemented code.
- Validate every package, schema, and test suite before publication.
- Do not claim media analysis, editing, rendering, export, or NLE automation unless those capabilities are implemented and tested end to end.
