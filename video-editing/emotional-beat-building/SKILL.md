---
name: emotional-beat-building
description: Structure and review the intended emotional progression of a sequence using editor-supplied beat, intensity, performance, and transition annotations. Use when shaping emotional arcs or diagnosing beat progression.
---
# Emotional Beat Building — Advanced Editorial Intelligence

## Purpose and governing principle

This skill supports the design and structural review of emotional progression across a video sequence. Emotion is not limited to sadness or crying. A sequence may move through anger, rage, joy, excitement, fear, tension, surprise, confusion, relief, hope, nostalgia, disgust, pride, affection, grief or mixed states. The editor defines the intended emotional meaning; the toolkit organises supplied annotations and tests their temporal structure.

**Governing principle:** analyse declared editorial intent and observable annotations. Do not claim to detect private emotional states or guarantee audience response.

A loud soundtrack is not proof of anger. Rapid cutting is not proof of excitement. A smile is not proof of happiness. A slow shot is not proof of sadness. Context, performance, juxtaposition, story information, sound-image relationships and audience interpretation all matter.

## Editorial workflow

1. Establish narrative context, point of view, audience, format, genre and sequence purpose.
2. Write the intended emotional journey in plain language before assigning technical values.
3. Divide the sequence into meaningful emotional beats. A beat is a unit of changing emotional meaning, not automatically one shot.
4. For each beat, annotate intended emotion(s), intensity, start/end, narrative function and evidence.
5. Group beats into named sections where useful; sections must be ordered, non-overlapping ranges.
6. Identify transitions: gradual build, escalation, release, reversal, contrast, interruption, unresolved overlap or deliberate ambiguity.
7. Annotate performance cues only when observed: pause, reaction, gesture, line delivery, breath, gaze or other relevant event.
8. Annotate visual and sound intentions separately. Record whether they reinforce, counterpoint or complicate the target emotion.
9. Run the toolkit, inspect findings, then review the actual sequence in context.
10. Revise timing and relationships based on playback, not numeric output alone.

## Emotion and intensity model

The default vocabulary includes anger, joy, sadness, fear, tension, surprise, confusion, relief, hope, nostalgia, disgust, pride, affection, grief, anticipation and calm. Custom labels are allowed. Multiple labels can coexist in one beat. Optional valence/arousal profiles are coarse descriptive coordinates for comparing configured labels, not universal psychological measurements.

Intensity is an editor-supplied value from 0 (subdued) to 10 (very pronounced). It is not a measured audience response. High intensity does not mean a beat is better. The duration-weighted mean covers annotated beat time only; unannotated gaps are excluded and reported separately through coverage metrics.

## JSON input

The canonical example is `templates/emotional-sequence.json`. Minimum structure:

~~~json
{
  "title": "Confrontation",
  "duration_seconds": 28,
  "beats": [
    {
      "id": "B01",
      "start_seconds": 0,
      "end_seconds": 5,
      "emotions": ["calm"],
      "intensity": 2,
      "purpose": "Establish restraint"
    }
  ]
}
~~~

Optional top-level fields:
- `context`: narrative and editorial context.
- `intended_resolution`: one of `release`, `resolved`, `unresolved`, `ambiguous`, `cyclical` or `open`. Ending diagnostics use this declared intention rather than assuming every sequence must resolve.
- `sections`: ordered, non-overlapping named ranges with an optional purpose.
- `emotion_profiles`: project-specific valence/arousal coordinates.

Optional beat fields:
- `transition_rationale`: human explanation for an emotional change.
- `narrative_function`: e.g. setup, escalation, reversal, consequence, release or unresolved ending.
- `performance`: annotations with `time_seconds`, `type`, optional `duration_seconds` and `note`. Markers and their durations must fit within the beat.
- `visual_cues` and `sound_cues`: supplied labels or descriptions.
- `audiovisual_relationship`: `reinforces`, `counterpoint`, `complicates` or `unspecified`.

All times must be finite numeric seconds relative to the same sequence start. Beats and sections must have positive duration, fit inside the sequence, and be ordered without overlap. Gaps between beats are allowed.

## Python toolkit

Run from this skill directory. Python 3.10+; standard library only.

~~~bash
python -m scripts.report_engine templates/emotional-sequence.json --profiles config/emotional_profiles.json --format markdown --output emotional-report.md
python -m scripts.report_engine templates/emotional-sequence.json --profiles config/emotional_profiles.json --format json --output emotional-report.json
python -m compileall -q scripts tests
python -m unittest discover -s tests -v
~~~

### Programmatic use

~~~python
import json
from pathlib import Path
from scripts.emotional_engine import analyze_project
from scripts.report_engine import render_markdown

project = json.loads(Path("templates/emotional-sequence.json").read_text(encoding="utf-8"))
profile_config = json.loads(Path("config/emotional_profiles.json").read_text(encoding="utf-8"))
report = analyze_project(
    project,
    profiles=profile_config["default_emotions"],
    settings=profile_config["diagnostics"],
)
Path("emotional-report.json").write_text(
    json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
)
Path("emotional-report.md").write_text(render_markdown(report), encoding="utf-8")
for finding in report["findings"]:
    print(finding["severity"], finding["code"], finding["message"])
~~~

### Inspecting a transition

~~~python
from scripts.emotion_transition_engine import compare_beats

left = {"id": "A", "start_seconds": 0, "end_seconds": 3, "emotions": ["anger"], "intensity": 3}
right = {"id": "B", "start_seconds": 3, "end_seconds": 6, "emotions": ["anger"], "intensity": 8}
transition = compare_beats(left, right)
print(transition["transition_type"])  # continuity_with_escalation
print(transition["intensity_delta"])
~~~

### Example performance and audiovisual annotation

~~~json
{
  "id": "B04",
  "start_seconds": 15,
  "end_seconds": 20,
  "emotions": ["anger", "fear"],
  "intensity": 8,
  "performance": [
    {"time_seconds": 16.2, "type": "pause", "duration_seconds": 0.6, "note": "Held pause before reply"},
    {"time_seconds": 17.1, "type": "line_delivery", "note": "Voice becomes more forceful"}
  ],
  "visual_cues": ["tight_framing", "restricted_movement"],
  "sound_cues": ["music_drops_out", "room_tone"],
  "audiovisual_relationship": "counterpoint",
  "transition_rationale": "Fear and anger coexist after the revelation"
}
~~~

These fields describe supplied editorial observations. They do not establish a diagnosis or guarantee audience reaction.

## Analysis and diagnostic model

- **Beat validation:** finite timestamps and intensity, unique IDs, normalized emotion labels, valid cue structures and in-beat performance markers.
- **Section mapping:** named ranges are validated and linked to every beat they intersect.
- **Transition analysis:** distinguishes continuation, same-emotion escalation/release, mixed-state shifts, sharp escalation/release and emotional contrast. Optional profile shifts compare configured valence/arousal centroids.
- **Intensity analysis:** reports annotated-time weighted mean, peak(s), range, local change rate, annotation coverage and unannotated duration.
- **Progression analysis:** describes the relative intensity shape without imposing a mandatory rise-peak-release formula.
- **Diagnostics:** gaps, unexplained emotion-set changes, short-window intensity spikes, configured valence reversals, repeated peaks, low annotation coverage, flat intensity across changing mood labels, declared-resolution mismatch, missing performance metadata and audiovisual counterpoint.
- **Recommendations:** each prompt retains the finding code and evidence that triggered it.

Diagnostic settings are in `config/emotional_profiles.json`. Thresholds are review triggers, not universal editing laws.

## Editorial safeguards

- Never equate editing metrics with emotional truth.
- Preserve mixed emotions instead of forcing a single label.
- Do not force every sequence into a rise-peak-release arc. Quiet, cyclical, fragmented and unresolved structures are valid.
- Do not remove silence, breaths, pauses or reactions solely to increase intensity.
- Do not assume music must mirror the picture. Counterpoint may be intentional.
- For documentary, interview and real-person material, preserve context and avoid using reaction shots or sound design to imply an unsupported state.
- Distinguish intended effect from verified audience response.

## Module map

- `scripts/beat_engine.py`: beat and section validation/normalisation.
- `scripts/intensity_engine.py`: weighted intensity, coverage, peaks and local slopes.
- `scripts/emotion_transition_engine.py`: emotion-set, intensity and profile transition analysis.
- `scripts/performance_emotion_engine.py`: supplied performance marker review.
- `scripts/audiovisual_emotion_engine.py`: supplied visual/sound cue relationships.
- `scripts/progression_engine.py`: progression shape and beat phases.
- `scripts/diagnostics_engine.py`: evidence-linked structural findings.
- `scripts/recommendation_engine.py`: actionable editorial review prompts.
- `scripts/emotional_engine.py`: analysis orchestration and section mapping.
- `scripts/report_engine.py`: CLI and JSON/Markdown rendering.

## Limitations

No video/audio decoding, facial-expression analysis, speech recognition, waveform analysis, audience testing, psychological diagnosis, automatic emotion classification, native NLE parsing, timeline modification or media export. The software validates and analyses structured annotations only.


## Python package installation

The distribution is `emotional-beat-building` and the import package is `emotional_beat_building`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
