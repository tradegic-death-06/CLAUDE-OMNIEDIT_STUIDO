# OMNIEDIT STUDIO

OMNIEDIT STUDIO is a collection of Claude skills and local tools for video-editing analysis, editorial planning, and supported video rendering. It helps editors assess footage, explore editing techniques, organize an edit, and verify technical properties of rendered files.

**OMNIEDIT STUDIO is not a non-linear editing application (NLE).** Its skills provide editorial guidance, while its command-line tools handle specific media-analysis, planning, rendering, and verification tasks.

## What you can do

- **Use editing skills with Claude:** get structured guidance for story, pacing, transitions, action continuity, and supporting footage.
- **Inspect media locally:** read technical media metadata and calculate selected audio, scene, visual, and motion measurements.
- **Measure cut points:** compare audio levels and silence around cut times, with optional face-position descriptors.
- **Prepare an edit plan:** organize source clips, timing, tracks, rationale, and evidence in a validated Editorial Decision List (EDL).
- **Render supported edits:** execute supported EDL operations with FFmpeg and check the resulting file.
- **Let Claude look and listen:** turn a video into timestamped contact sheets, waveform and spectrogram pictures and loudness numbers with `omniedit-perceive`, so a review can rest on what the footage and sound look like, not only on metadata.
- **Review technical reports:** inspect media measurements, render verification results, and a frame contact sheet.

## Video-editing skills

The repository includes independent skills. Install only the skills you need.

| Skill | What it helps with |
|---|---|
| [Core Editing](video-editing/core-editing/SKILL.md) | Editorial assessment, media inventory, technical checks, and project-folder reviews |
| [Story Structure](video-editing/story-structure/SKILL.md) | Narrative structure, story beats, scene purpose, and progression |
| [Pacing and Rhythm](video-editing/pacing-and-rhythm/SKILL.md) | Shot duration, cut intervals, sequence density, and timing |
| [Emotional Beat Building](video-editing/emotional-beat-building/SKILL.md) | Structuring editor-defined emotional beats and their progression |
| [J-Cut and L-Cut](video-editing/j-cut-l-cut/SKILL.md) | Picture and audio timing, pre-laps, post-laps, and sound bridges |
| [Match Cut](video-editing/match-cut/SKILL.md) | Matching or contrasting composition, movement, subject, colour, ideas, and sound |
| [Smash Cut](video-editing/smash-cut/SKILL.md) | Scoring abrupt transitions and deliberate contrast, with overuse warnings |
| [Cutting on Action](video-editing/cutting-on-action/SKILL.md) | Evaluating candidate edit points across an action |
| [Cutaways and B-Roll](video-editing/cutaways-and-b-roll/SKILL.md) | Selecting and assessing supporting footage using supplied asset information |
| [Jump Cut](video-editing/jump-cut/SKILL.md) | Judging cuts inside one camera setup: glitch risk, which part causes it, fixes with numbers, and cadence problems, from supplied measurements |
| [Continuity Editing](video-editing/continuity-editing/SKILL.md) | Judging cuts inside a scene for 180 degree, screen-direction, eyeline, action, prop, light and sound continuity: error risk, fixes with numbers and scene findings, from supplied annotations |
| [Multicam Editing](video-editing/multicam-editing/SKILL.md) | Judging angle switches in a multicamera programme for sync drift, wrong-speaker coverage, 180 and 30 degree breaches, camera mismatch and ping-pong rhythm: ranked cuts with replacement angles, resync windows and grade fixes, from supplied annotations |

Browse the [Video Editing collection](video-editing/README.md) for more detail.

## Use a skill with Claude

Each skill is a separate folder containing a `SKILL.md` file. You can upload a skill to Claude.ai or install it for Claude Code.

### Claude.ai

1. Open the folder for the skill you want, for example `video-editing/story-structure/`.
2. Create a ZIP archive of the **contents of that folder**, so `SKILL.md` is at the root of the ZIP.
3. In Claude, open **Settings → Capabilities → Skills** (the exact labels may vary).
4. Choose the option to upload or create a skill, then select the ZIP file.
5. Enable the skill and use it in a conversation.

Create a separate ZIP for each skill you want to upload.

### Claude Code

Copy the skill folder into your personal Claude Code skills directory:

**macOS / Linux**
```bash
mkdir -p ~/.claude/skills
cp -R video-editing/story-structure ~/.claude/skills/story-structure
```

**Windows PowerShell**
```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse .\video-editing\story-structure "$HOME\.claude\skills\story-structure"
```

Replace `story-structure` with the folder name of another skill. Refer to the official Claude documentation for the latest account, workspace, and installation requirements.

## Local media and editing tools

The Python tools run locally on your computer. They do not upload your footage to this repository.

**Requirements:** Python 3.11 or newer. Media inspection and rendering commands also require FFmpeg and FFprobe installed and available on your system `PATH`.

Run commands from the repository root.

### 1. Inspect a video

Install the media package:

```bash
python -m pip install -e './media[test]'
```

Create a technical evidence report:

```bash
python -m media.annotate input.mp4 --output evidence.json
```

Optional sampled-frame and motion measurements:

```bash
python -m pip install -e './media[vision,test]'
python -m media.annotate input.mp4 --output evidence.json --visual --motion
```

The report can include stream metadata, candidate scene boundaries, audio loudness, silence, clipping, onset and rough-tempo measurements, plus optional visual and motion descriptors.

### 2. Measure audio around edit points

Prepare a JSON file containing cut IDs and their times in seconds:

```json
{
  "cuts": [
    {"id": "cut-1", "time": 12.48},
    {"id": "cut-2", "time": 24.10}
  ]
}
```

Run:

```bash
omniedit-media measure-cuts input.mp4 --cuts cuts.json --output measures.json
```

The command reports audio level, estimated room tone, and continuous near-cut silence for the tail and head of each cut. It can label supported pause or noise conditions. Optional OpenCV face detection reports a face-position descriptor when available. Missing audio or unavailable face detection is reported rather than guessed.

### 3. Prepare and validate an edit plan

Install the planning tools:

```bash
python -m pip install -e './brain[test]'
```

Compile an editorial plan into an EDL and validate it:

```bash
omniedit-plan brain/examples/documentary-plan.json --output assembly.edl.json
omniedit-edl assembly.edl.json
```

An EDL records source references, clip in/out points, timeline positions, tracks, editorial intent, rationale, and evidence references. EDL 1.1 also describes supported transitions, speed changes, framing adjustments, audio operations, rectangular delogo/inpaint, and text/title clips.

### 4. Render and check an edit

Install the rendering tools:

```bash
python -m pip install -e './render[test]'
```

Render a validated EDL and verify the output:

```bash
omniedit-render render assembly.edl.json --output final.mp4
omniedit-render verify final.mp4
omniedit-render evidence final.mp4 --output-dir reports/final
```

The evidence report includes technical checks such as duration, frame rate, frame count, codecs, loudness, black and silence intervals, and audio/video synchronization. It also creates a frame contact sheet for visual review.

## Important limitations

- Skills are decision-support tools. They do not independently understand every visual or audio event in your footage.
- Media measurements are technical indicators, not proof of story meaning, emotion, subject identity, or the best edit.
- Scene boundaries and audio events are candidates that require editorial review.
- Face detection is optional and can miss faces or return inaccurate results. It is not identity recognition.
- The EDL validator checks structure and timing contracts; a valid EDL does not guarantee a good edit.
- The renderer executes only the operations it supports. Unsupported instructions are rejected rather than silently ignored.
- Always review the rendered video and listen to the complete output before using or publishing it.

## Safety, security and contributing

- [Security policy](SECURITY.md)
- [Contributing guidelines](CONTRIBUTING.md)
- [Safety rules and usage limits](docs/SAFETY_AND_USAGE_LIMITS.md)
- [Community contribution rules](docs/COMMUNITY_CONTRIBUTIONS.md)

## More information

- [Video Editing skills](video-editing/README.md)
- [Media tools and output details](media/README.md)
- [Editorial planning and EDL](brain/README.md)
- [Rendering commands and supported features](render/README.md)
