# Emotional Beat Building — Advanced Editorial Intelligence

## Purpose and governing principle

Emotional Beat Building helps an editor design and inspect the emotional architecture of a sequence. Emotion is not limited to sadness or crying. A sequence may move through anger, joy, fear, tension, surprise, confusion, relief, hope, nostalgia, disgust, pride, affection, grief or mixed states. The editor defines the intended emotional meaning; the toolkit organises supplied annotations and tests their temporal structure.

**Governing principle:** analyse declared editorial intent and observable annotations; do not claim to detect private emotional states or guarantee audience response.

A loud soundtrack is not proof of anger. Rapid cutting is not proof of excitement. A smile is not proof of happiness. A slow shot is not proof of sadness. Context, performance, juxtaposition, story information, sound-image relationships and audience interpretation all matter.

## Editorial workflow

1. Establish narrative context, point of view, audience, format, genre and sequence purpose.
2. Write the intended emotional journey in plain language before assigning technical values.
3. Divide the sequence into meaningful emotional beats. A beat is a unit of changing emotional meaning, not automatically one shot.
4. For each beat, annotate intended emotion(s), intensity, start/end, narrative function and evidence.
5. Identify transitions: gradual build, escalation, release, reversal, contrast, interruption, unresolved overlap or deliberate ambiguity.
6. Annotate performance cues only when observed: pause, reaction, gesture, line delivery, breath, gaze or other relevant event. Describe the cue; do not diagnose the performer.
7. Annotate visual and sound intentions separately. Record whether they reinforce, counterpoint or complicate the target emotion.
8. Run the toolkit, inspect findings, then review the actual sequence in context.
9. Revise timing and relationships based on playback, not numeric output alone.

## Emotion model

The default vocabulary includes anger, joy, sadness, fear, tension, surprise, confusion, relief, hope, nostalgia, disgust, pride, affection, grief, anticipation and calm. Custom labels are allowed when configured. Multiple labels can coexist in one beat. The model stores optional valence and arousal coordinates for editorial comparison; these are coarse descriptive dimensions, not a universal psychology or objective emotion scale.

Intensity is an editor-supplied value from 0 (subdued) to 10 (very pronounced). It is not a measured audience response. A high intensity does not mean a beat is better.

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
    },
    {
      "id": "B02",
      "start_seconds": 5,
      "end_seconds": 10,
      "emotions": ["suspicion", "tension"],
      "intensity": 5,
      "purpose": "Introduce doubt",
      "transition_rationale": "A new piece of information changes the relationship"
    }
  ]
}
~~~

Optional beat fields:
- `transition_rationale`: human explanation for an abrupt or important change.
- `performance`: list of annotations with `time_seconds`, `type`, optional `duration_seconds`, `note`.
- `visual_cues` and `sound_cues`: lists of supplied labels or descriptions.
- `narrative_function`: e.g. setup, escalation, reversal, consequence, release or unresolved ending.

Optional top-level fields:
- `context`: narrative and editorial context.
- `sections`: named ranges with intended emotional purpose.
- `emotion_profiles`: project-specific valence/arousal coordinates.

All times must be numeric seconds relative to the same sequence start. Beats must have positive duration, fit inside the sequence, and be ordered without overlap. Gaps are allowed but are reported for review.

## Python toolkit

Run from this skill directory. The toolkit uses only Python's standard library and requires Python 3.10 or newer.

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
from scripts.report_engine import analyze_project, render_markdown

project = json.loads(
    Path("templates/emotional-sequence.json").read_text(encoding="utf-8")
)
report = analyze_project(project)
Path("emotional-report.json").write_text(
    json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
)
Path("emotional-report.md").write_text(
    render_markdown(report), encoding="utf-8"
)
for finding in report["findings"]:
    print(finding["severity"], finding["code"], finding["message"])
~~~

### Inspecting a beat transition

~~~python
from scripts.emotion_transition_engine import compare_beats

left = {"emotions": ["calm"], "intensity": 2}
right = {"emotions": ["anger"], "intensity": 9}
transition = compare_beats(left, right)
print(transition["transition_type"])
print(transition["intensity_delta"])
~~~

### Supplying performance and sound/visual annotations

~~~json
{
  "id": "B04",
  "start_seconds": 15,
  "end_seconds": 20,
  "emotions": ["anger", "fear"],
  "intensity": 8,
  "performance": [
    {
      "time_seconds": 16.2,
      "type": "pause",
      "duration_seconds": 0.6,
      "note": "A held pause before the reply"
    },
    {
      "time_seconds": 17.1,
      "type": "line_delivery",
      "note": "Voice becomes more forceful"
    }
  ],
  "visual_cues": ["tight_framing", "restricted_movement"],
  "sound_cues": ["music_drops_out", "room_tone"],
  "transition_rationale": "Fear and anger coexist after the revelation"
}
~~~

The annotations describe supplied editorial observations. They do not establish a diagnosis or guarantee an audience reaction.

## Module map

- `scripts/beat_engine.py`: validates, normalises and indexes emotional beats.
- `scripts/intensity_engine.py`: calculates duration-weighted intensity, local changes and peaks.
- `scripts/emotion_transition_engine.py`: compares adjacent emotion sets and intensity changes.
- `scripts/performance_emotion_engine.py`: checks supplied performance annotations against beat boundaries.
- `scripts/audiovisual_emotion_engine.py`: summarises supplied visual/sound cue labels and explicit alignment intent.
- `scripts/progression_engine.py`: builds the ordered emotional progression and phase descriptions.
- `scripts/diagnostics_engine.py`: creates evidence-linked structural findings.
- `scripts/recommendation_engine.py`: turns findings into bounded editorial review prompts.
- `scripts/emotional_engine.py`: orchestrates analysis.
- `scripts/report_engine.py`: CLI and JSON/Markdown rendering.

## Diagnostic interpretation

Findings are prompts, not automatic corrections. Examples include:
- `EMOTIONAL_GAP`: an unannotated interval exists between beats.
- `UNEXPLAINED_EMOTIONAL_REVERSAL`: adjacent beats change emotion sharply without a supplied rationale.
- `INTENSITY_SPIKE`: intensity changes sharply over a short interval.
- `REPEATED_PEAKS`: multiple nearby beats share the sequence's maximum intensity.
- `UNANNOTATED_PERFORMANCE`: a beat has no supplied performance cues; this is a reminder to review, not proof of missing acting.
- `AUDIOVISUAL_COUNTERPOINT`: supplied cue intent is explicitly marked as counterpoint; it is not automatically an error.

## Editorial safeguards

- Never equate editing metrics with emotional truth.
- Do not flatten mixed emotions into a single label.
- Do not force every sequence into a rise-peak-release curve. Quiet, cyclical, fragmented and unresolved structures are valid.
- Do not remove silence, breaths, pauses or reactions solely to increase intensity.
- Do not assume music must mirror the picture. Counterpoint may be intentional.
- For documentary, interview and real-person material, preserve context and avoid using reaction shots or sound design to imply an unsupported state.
- Keep the audience's interpretive freedom; distinguish intended effect from verified effect.

## Limitations

No video or audio decoding, face or expression analysis, speech recognition, waveform analysis, audience testing, psychological diagnosis, automatic emotion classification, native NLE parsing, timeline modification or media export. The software validates and analyses structured annotations only.
