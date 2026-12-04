---
name: pacing-and-rhythm
description: Analyze shot durations, cut intervals, section density, supplied tempo maps, and annotated performance timing. Use when reviewing pacing, rhythm, or cut-density patterns.
---
# Pacing and Rhythm — Advanced Editorial Intelligence

## Purpose

Pacing and Rhythm helps an editor inspect temporal structure across shot duration, cut intervals, section density, musical timing, annotated performance events and candidate cut positions. It separates measurable timing evidence from editorial interpretation.

The governing rule is: measure what the supplied data can support; interpret what only the sequence can reveal; never confuse a metric with an editorial decision.

This skill does not inspect source media, detect audio beats, infer emotion, or modify an NLE timeline. It is an analysis and decision-support toolkit.

## Editorial operating model

When asked to improve pacing, Claude should:
1. Establish the sequence's dramatic purpose, audience, format, genre, point of view and intended emotional progression.
2. Distinguish shot duration, cut interval, cut density, internal shot movement, dialogue rhythm, musical pulse and performance timing. These are related but not interchangeable.
3. Identify the evidence available: timeline metadata, declared section goals, supplied tempo map, meter, subdivisions, musical accents, phrase annotations and performance markers.
4. Diagnose patterns without labelling them inherently good or bad.
5. Generate viable alternatives and state trade-offs in clarity, performance, story, continuity, sound and rhythm.
6. Compare alternatives in playback and in the surrounding sequence. Do not select a cut from statistics alone.
7. Reassess the revised passage without relying on the report.

### Editorial priorities

- Preserve story meaning, speaker intent and documentary integrity.
- Do not remove pauses, breaths or reactions mechanically.
- Do not force every cut onto a beat, downbeat or phrase boundary.
- Treat deliberate irregularity, silence and sustained duration as valid choices.
- When evidence is incomplete, state what cannot be concluded and request missing annotation rather than inventing it.

## Analysis dimensions

### Shot timing and cut rhythm

Shot duration is the length of an individual shot. Cut interval is the time between consecutive cut events. Cut density is the number of cut events per unit of sequence time. A sequence can have low cut density but intense internal movement, or high cut density without emotional urgency.

The rhythm engine describes interval distribution, mean, median, coefficient of variation, repeated interval runs, possible short-long alternation, clusters of unusually short intervals relative to the sequence mean, broad interval shortening or lengthening, and local transitions between adjacent intervals. These are statistical descriptions, not genre classification or quality ratings.

### Section tempo

The tempo engine measures cut density inside declared sections or fixed analysis windows. Use section boundaries that correspond to meaningful narrative or editorial units. Record the intended function of each section; a density change is only useful when interpreted against that function.

### Musical timing

The music engine accepts either a constant BPM and offset, or a tempo_map of non-overlapping segments with start_seconds, end_seconds, bpm and optional offset_seconds.

It can also compare cuts with meter and meter_map (beats_per_bar, unit and bar-phase anchor), subdivisions per beat (supported values: 1, 2, 3, 4, 6 or 8), explicitly annotated accents and explicitly annotated phrase boundaries.

Each tempo-map segment has its own beat-grid anchor. A meter_map can define non-overlapping meter segments and an optional beat_anchor_seconds for bar-phase changes. Supply anchors that match the actual recording and tempo/meter transitions. Do not assume that a tempo change automatically begins on a bar line.

The engine performs arithmetic against supplied metadata. It does not analyse waveforms, infer BPM, detect downbeats or verify phrase boundaries. Swing, rubato, polymeter, pickups and expressive microtiming require human review.

### Performance timing

Supported annotation types: pause, reaction, gesture, line_end, emphasis, breath, dialogue_start, dialogue_end, overlap and other.

A marker can include duration_seconds, speaker_id, shot_id and a note. The report identifies markers near cut boundaries and cuts falling inside annotated events. This helps an editor inspect the complete beat of performance, including the listener's response.

Annotations must use sequence-relative seconds. Do not mix source timecode and sequence time. The engine does not transcribe, diarize speakers, detect breaths or infer emotional states.

### Alternative cut comparison

Provide candidate positions in cut_alternatives. The comparison reports candidate time and rationale, whether it falls inside a supplied shot, proximity to existing cuts and annotated performance events, and proximity to the nearest supplied music-grid position.

The tool does not rank alternatives. The editor must compare actual playback for story clarity, performance, continuity, sound, visual motivation and emotional effect.

## Python toolkit

The implementation uses Python's standard library and requires Python 3.10 or newer. Run commands from this skill directory.

### Full report

~~~bash
python scripts/report_engine.py templates/pacing-analysis.json --format markdown --profile config/pacing_profiles.json --profile-name neutral --output pacing-report.md
python scripts/report_engine.py templates/pacing-analysis.json --format json --output pacing-report.json
python -m compileall -q scripts tests
python -m unittest discover -s tests -v
~~~

Named profiles are neutral, short_form_review and long_form_review. Profile thresholds are inspection triggers, not universal shot-length rules.

### Advanced music input

~~~json
{
  "music": {
    "tempo_map": [
      {"start_seconds": 0, "end_seconds": 16, "bpm": 96, "offset_seconds": 0},
      {"start_seconds": 16, "end_seconds": 32, "bpm": 108, "offset_seconds": 16}
    ],
    "meter": {"beats_per_bar": 4, "unit": 4},
    "subdivision": 2,
    "alignment_tolerance_ms": 45,
    "accents": [{"time_seconds": 8.75, "label": "impact"}],
    "phrases": [{"id": "P01", "start_seconds": 0, "end_seconds": 8, "label": "opening"}]
  }
}
~~~

A tempo-map segment is expressed in sequence-relative seconds. offset_seconds is the local beat-grid anchor for that segment. Segments must not overlap. Gaps are permitted but cuts outside a declared segment use the nearest segment; avoid relying on that fallback for critical analysis.

### Performance annotations and cut alternatives

~~~json
{
  "performance_markers": [
    {
      "id": "reaction-01",
      "type": "reaction",
      "time_seconds": 16.8,
      "duration_seconds": 0.7,
      "shot_id": "S05",
      "speaker_id": "interviewee",
      "note": "Annotated response after the question"
    }
  ],
  "cut_alternatives": [
    {"id": "earlier", "cut_time_seconds": 16.8, "rationale": "Cut on the reaction"},
    {"id": "later", "cut_time_seconds": 17.1, "rationale": "Allow the reaction to complete"}
  ]
}
~~~

All marker and candidate times must use the same sequence-relative timebase as the shot list. Candidate positions must fall within the supplied sequence duration.

### Python integration

~~~python
import json
from pathlib import Path
from scripts.report_engine import analyze_project, render_markdown

project = json.loads(Path("templates/pacing-analysis.json").read_text(encoding="utf-8"))
profile = {
    "review_shot_below_seconds": 0.4,
    "review_shot_above_seconds": 12.0,
    "section_density_change_review_cpm": 8.0,
}
report = analyze_project(project, profile)
Path("pacing-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
Path("pacing-report.md").write_text(render_markdown(report), encoding="utf-8")
for finding in report["findings"]:
    print(finding["severity"], finding["code"], finding["message"])
~~~

### Module map

- scripts/timeline_engine.py: validates shot boundaries, derives cuts and reports gaps/overlaps.
- scripts/rhythm_engine.py: analyses interval distribution, repetition, alternation, clusters and transitions.
- scripts/tempo_engine.py: measures cut density in sections or fixed windows.
- scripts/music_engine.py: compares cuts with supplied tempo maps, meter, subdivisions, accents and phrases.
- scripts/performance_engine.py: relates annotated performance events and durations to cuts.
- scripts/pacing_diagnostics.py: emits evidence-linked review findings.
- scripts/recommendation_engine.py: provides bounded review options and compares candidate cut positions without ranking taste.
- scripts/report_engine.py: orchestrates analysis and renders JSON or Markdown.

## Diagnostic interpretation

Finding codes include VERY_SHORT_SHOT_REVIEW, LONG_SHOT_REVIEW, HIGHLY_REGULAR_CUT_PATTERN, POSSIBLE_ALTERNATING_RHYTHM, CLUSTERED_CUT_ACTIVITY, GLOBAL_RHYTHM_TREND, SECTION_TEMPO_SHIFT, CUTS_OUTSIDE_BEAT_TOLERANCE, MUSICAL_TEMPO_MAP_PRESENT, CUT_NEAR_MUSICAL_PHRASE_BOUNDARY, PERFORMANCE_MARKER_NEAR_CUT, CUT_DURING_PERFORMANCE_EVENT, TIMELINE_GAP and SHOT_OVERLAP.

Every recommendation is a review prompt. No code path modifies source media or an editing timeline.

## Validation and tests

~~~bash
python -m compileall -q scripts tests
python -m unittest discover -s tests -v
python scripts/report_engine.py templates/pacing-analysis.json --format json --output /tmp/pacing-report.json
python scripts/report_engine.py templates/pacing-analysis.json --format markdown --output /tmp/pacing-report.md
~~~

Tests use synthetic timing metadata. They do not certify artistic quality or replace playback review.

## Limitations

- No video/audio decoding, waveform analysis, automatic beat detection, transcription or source-media inspection.
- No emotion recognition, audience-attention measurement or automatic judgement of narrative meaning.
- No native NLE project parsing, multi-track compositing model, nested sequences, speed ramps, freeze frames or retiming.
- No verification of supplied BPM, tempo-map anchors, meter, accents, phrase boundaries or performance annotations.
- The constant-tempo grid and piecewise tempo map are simplified models; expressive timing and complex meter require human interpretation.
- Flattened shot-list gaps and overlaps may not represent actual multi-track timeline structure.
- No automatic cut selection, timeline modification or media export.

## Reference map

- references/temporal-editing-theory.md: temporal construction, duration and evidence hierarchy.
- references/rhythmic-patterns.md: regularity, variation, alternation and pattern disruption.
- references/emotional-timing.md: reaction, pause, silence and ethical timing.
- references/music-and-sound-rhythm.md: pulse, meter, subdivisions, tempo maps, accents and phrases.
- references/performance-and-reaction-timing.md: annotated performance cues and dialogue safeguards.
- references/advanced-pacing-diagnostics.md: architecture, interpretation and reproducibility.
- references/sources.md: research sources and implementation rationale.


## Python package installation

Distribution: `pacing-and-rhythm`; import package: `pacing_and_rhythm`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
