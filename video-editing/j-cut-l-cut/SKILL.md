---
name: j-cut-l-cut
description: Plan and diagnose J-cuts, L-cuts, straight cuts, and sound bridges using supplied picture and audio timing annotations. Use when planning dialogue transitions or evaluating audio-picture overlap.
---
# J-Cut and L-Cut — Advanced Split-Edit Intelligence

## Purpose

This skill designs, inspects and diagnoses the timing relationship between picture and sound at a visual transition. A split edit moves the sound transition away from the picture cut. The audio and picture no longer change at the same instant.

The technique is not a transition preset. It is a narrative timing decision: which information should the audience hear before seeing, and which sound should remain after the image has moved on?

## Core definitions

### J-cut — incoming audio prelap

The sound associated with the incoming shot or scene begins before the picture changes to it and continues across the picture cut. The audience hears the next visual world before seeing it. This can establish a location, introduce a speaker, carry a line across the transition, create anticipation, or prepare a change in context.

### L-cut — outgoing audio postlap

The sound associated with the outgoing shot or scene continues after the picture has changed to the next shot. The audience keeps hearing the previous visual world while seeing new information. This can preserve a line's meaning, let a reaction register, maintain conversational continuity, or allow a scene's sound to linger.

### Combined J+L transition

Incoming-source audio begins before the picture cut while outgoing-source audio continues after it. Both sides of the split edit are active around the same visual boundary. This can create a rich overlap, but competing dialogue or important sound events may become difficult to understand.

### Straight cut and other sound bridges

A straight cut changes picture and associated sound together. A continuous music bed, room tone, voiceover or sound effect crossing a cut is not automatically a J-cut or L-cut. The source relationship matters. If the audio cannot be attributed to the incoming or outgoing shot/scene, report it as an other-source bridge rather than guessing.

## Editorial reasoning

Use a J-cut when the sound should lead the audience toward the next image. Typical questions:
- Does the incoming sound provide useful orientation, anticipation or continuity?
- Is the sound's source understandable before the image reveals it?
- Does the prelap reveal a character, location or story fact too early?
- Is the lead long enough to register but not so long that the current image becomes misleading?
- Does dialogue remain clear against the outgoing scene's sound?

Use an L-cut when the outgoing sound should remain meaningful after the image changes. Typical questions:
- Does the line need to finish over a listener's reaction?
- Does the outgoing sound preserve thought, emotional continuity or spatial logic?
- Has the new image earned the continued sound?
- Does the postlap become repetitive, confusing or contextually misleading?
- Is the previous speaker still meant to hold the audience's attention?

Use both only when the two sound sources have distinct jobs. Separate their timing and listen to the overlap in context. Do not assume that more overlap is more cinematic.

## Advanced operating workflow

1. **Define the picture boundary.** Identify the outgoing and incoming picture clips and confirm whether this is a hard cut. A dissolve, overlap or picture gap needs a different transition model.
2. **Identify audio provenance.** Label which shot or scene each dialogue, production sound, ambience, music or effect belongs to. Do not infer provenance from track position alone.
3. **Map the audio edit independently.** Record the timeline start/end of every relevant audio segment, not merely its source-media in/out points.
4. **Measure the split.** For a J-cut, measure how far incoming-source audio begins before the picture cut. For an L-cut, measure how far outgoing-source audio continues after it.
5. **Check source handles.** If source pre-roll/post-roll availability is known, record it and compare it with the required lead/lag. Unknown handle availability remains unknown; it is not assumed to be zero.
6. **Review dialogue overlap.** If both sides contain dialogue or voiceover, check speaker priority, intelligibility, line completion, room tone, crossfades and mix automation in playback.
7. **Review the transition's purpose.** Check anticipation, orientation, continuity, reaction, disclosure, point of view and scene geography.
8. **Audition alternatives.** Compare synchronous, J-only, L-only and combined versions where motivated. Change one variable at a time.
9. **Review in context.** Listen before and after the cut, not only to an isolated transition. Confirm that the bridge does not create a false spatial, temporal or causal relationship.
10. **Keep the editorial decision human.** Metrics describe the supplied timeline; they do not determine whether a cut works.

## Input contract

Canonical example: `templates/jl-sequence.json`.

Required top-level fields:
- `title`: non-empty sequence name.
- `duration_seconds`: finite positive duration.
- `shots`: at least two chronological, non-overlapping picture clips.
- `audio_segments`: list of separately placed audio clips; it may be empty.

Optional top-level fields:
- `frame_rate`: positive frame rate for rounded frame reporting.
- `context`: editorial context.

Picture clip fields:
- `id`, `start_seconds`, `end_seconds`: required.
- `scene_id`: optional, non-empty identifier for a declared scene.

Audio segment fields:
- `id`, `start_seconds`, `end_seconds`: required.
- `source_shot_id`: optional provenance reference to a picture clip.
- `source_scene_id`: optional provenance reference to a declared scene. Use this only when the adjacent picture clips have distinct scene IDs. Do not provide both source fields.
- `role`: `dialogue`, `production_sound`, `ambience`, `music`, `sound_effect`, `voiceover` or `other`.
- `track_id`: optional track label, default `A1`.
- `speaker_id`, `note`: optional human annotations.
- `available_preroll_seconds`, `available_postroll_seconds`: optional declared source-handle amounts.
- `fade_in_seconds`, `fade_out_seconds`: optional declared fade durations.

All timestamps use one sequence-relative seconds timebase. The tool does not accept mixed source timecode and sequence time. Audio segments must lie within the declared sequence duration. Picture clips must be in chronological order and may not overlap in this single-lane model. Picture gaps are permitted as input, but transitions across non-contiguous picture boundaries are not classified as J/L.

## Classification rules

Let `T` be the picture cut time.

- **J-cut:** the incoming source's audio segment satisfies `audio.start < T < audio.end`.
  - Lead = `T - audio.start`.
  - Continuation after cut = `audio.end - T`.
- **L-cut:** the outgoing source's audio segment satisfies `audio.start < T < audio.end`.
  - Lag = `audio.end - T`.
  - Pre-cut duration = `T - audio.start`.
- **J+L:** at least one J-cut segment and one L-cut segment are active at the same picture boundary.
- **Other-source bridge:** audio spans the cut, but provenance does not identify the outgoing or incoming source. It is not relabelled as J/L.
- **No split edit:** no attributed incoming or outgoing audio segment crosses the picture cut.

A prelap that ends exactly at the picture cut is not a complete J-cut under this analyser's rule because it does not continue into the incoming picture. An outgoing clip that ends exactly at the cut is not an L-cut.

If the incoming/outgoing clips share a scene ID, scene-level provenance is ambiguous at an intra-scene cut. Use shot-level provenance for precise classification.

## Python toolkit

Python 3.10+, standard library only. Run from this skill directory:

```bash
python -m scripts.report_engine templates/jl-sequence.json --settings config/jl_settings.json --format markdown --output jl-report.md
python -m scripts.report_engine templates/jl-sequence.json --settings config/jl_settings.json --format json --output jl-report.json
python -m compileall -q scripts tests
python -m unittest discover -s tests -v
```

### Programmatic analysis

```python
import json
from pathlib import Path
from scripts.jl_engine import analyze_project
from scripts.report_engine import render_markdown

project = json.loads(Path("templates/jl-sequence.json").read_text(encoding="utf-8"))
settings = json.loads(Path("config/jl_settings.json").read_text(encoding="utf-8"))
report = analyze_project(project, settings)

Path("jl-report.json").write_text(
    json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
)
Path("jl-report.md").write_text(render_markdown(report), encoding="utf-8")

for transition in report["transitions"]:
    print(transition["transition_id"], transition["classification"])
    for bridge in transition["j_cuts"]:
        print("J lead:", bridge["lead"]["duration_frames"], "frames")
    for bridge in transition["l_cuts"]:
        print("L lag:", bridge["lag"]["duration_frames"], "frames")
```

### Annotating a J-cut

```json
{
  "id": "incoming-dialogue",
  "source_shot_id": "SHOT_B",
  "role": "dialogue",
  "track_id": "A1",
  "start_seconds": 8.4,
  "end_seconds": 13.2,
  "speaker_id": "speaker_b",
  "available_preroll_seconds": 0.8,
  "note": "Incoming speaker begins before the picture reveals them"
}
```

If the picture cut is at 9.0 seconds, the incoming audio leads by 0.6 seconds and continues 4.2 seconds after the cut. The reported handle check compares the declared 0.8-second pre-roll with the 0.6-second required lead.

### Annotating an L-cut

```json
{
  "id": "outgoing-dialogue",
  "source_shot_id": "SHOT_A",
  "role": "dialogue",
  "track_id": "A1",
  "start_seconds": 5.0,
  "end_seconds": 9.45,
  "speaker_id": "speaker_a",
  "available_postroll_seconds": 0.6,
  "note": "Previous speaker's final phrase continues over the listener"
}
```

If the picture cut is at 9.0 seconds, the outgoing audio lags by 0.45 seconds. The declared 0.6-second post-roll is sufficient according to the supplied metadata.

### Scene-level provenance

```json
{
  "id": "next-scene-ambience",
  "source_scene_id": "SCENE_B",
  "role": "ambience",
  "track_id": "A2",
  "start_seconds": 8.7,
  "end_seconds": 12.0
}
```

Scene-level classification is allowed only if the outgoing and incoming picture clips carry different, explicit `scene_id` values. If both clips share the same scene ID, scene-level attribution cannot distinguish the two sides of an intra-scene cut.

## Diagnostics and review triggers

- `NON_CONTIGUOUS_PICTURE_BOUNDARY`: a picture gap or overlap prevents a single hard-cut classification.
- `UNATTRIBUTED_OR_OTHER_SOURCE_BRIDGE`: audio crosses the cut but is not attributed to either adjacent shot/scene.
- `COMBINED_J_AND_L_BRIDGE`: both incoming and outgoing source audio cross the cut.
- `VERY_SHORT_J_CUT` / `VERY_SHORT_L_CUT`: bridge duration is below the configured review threshold.
- `LONG_J_CUT_REVIEW`: incoming audio leads substantially; check premature disclosure and context.
- `LONG_L_CUT_REVIEW`: outgoing audio continues substantially; check relevance over the new picture.
- `INSUFFICIENT_J_CUT_HANDLE` / `INSUFFICIENT_L_CUT_HANDLE`: declared source handles are shorter than the required lead or lag.
- `PRELAP_DOES_NOT_CROSS_PICTURE_CUT`: incoming-source sound begins early but does not continue into the incoming picture.
- `DIALOGUE_BRIDGE_INTELLIGIBILITY_REVIEW`: dialogue/voiceover from both sides overlaps; check intelligibility and mix priority.

Thresholds are configurable in `config/jl_settings.json`. A finding is not proof of an error. Short bridges can be deliberate; long bridges can be effective when motivated.

## Module map

- `scripts/timeline_engine.py`: input validation, timebase and provenance normalization.
- `scripts/bridge_engine.py`: J/L classification, durations and frame conversion.
- `scripts/diagnostics_engine.py`: evidence-linked review triggers.
- `scripts/recommendation_engine.py`: context-sensitive editorial prompts.
- `scripts/jl_engine.py`: end-to-end orchestration and summary counts.
- `scripts/report_engine.py`: CLI and JSON/Markdown rendering.
- `schemas/`: input and report contracts.
- `tests/`: synthetic unit and CLI regression tests.

## Editorial safeguards

- Do not use a J-cut merely to create a transition if the incoming sound reveals information that should remain hidden.
- Do not use an L-cut to keep a previous speaker dominant when the new image should take over.
- Do not let overlapping dialogue obscure either line. Listen to the actual mix.
- Preserve breaths, pauses and reaction timing when they carry meaning.
- Music and ambience can bridge scenes without being classified as J/L; source provenance must be explicit.
- Avoid creating a false impression of location, time, speaker identity or causal continuity.
- Do not assume every picture cut needs an audio overlap. A synchronous cut or intentional silence may be stronger.

## Limitations

- No media decoding, waveform analysis, loudness metering, automatic dialogue detection, transcription or speaker identification.
- No automatic source-provenance inference.
- No NLE project parsing, timeline modification, clip trimming, crossfade creation or media export.
- Single picture lane only; picture overlaps, dissolves, nested sequences and multi-camera compositing are not classified.
- Audio levels, fades, phase, room tone, acoustic continuity and dialogue intelligibility are not measured.
- Source handle sufficiency is only checked when the user supplies available pre-roll/post-roll values.
- Frame values are rounded from decimal-second timing and the supplied frame rate; no native timecode parser is included.
- The engine validates structural timing metadata, not whether the edit is artistically effective.

## References

See `references/sources.md` for the definition sources and implementation boundaries.


## Python package installation

Distribution: `j-cut-l-cut`; import package: `j_cut_l_cut`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
