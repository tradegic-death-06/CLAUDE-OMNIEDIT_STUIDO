---
name: pacing-and-rhythm
description: Analyze and shape shot timing, cut rhythm, sequence tempo, music alignment, performance pauses, and emotional timing. Use when diagnosing pacing, comparing timing alternatives, reviewing cut patterns, or designing the rhythmic progression of a video sequence.
---

# Pacing and Rhythm

## Role

Operate as an editorial timing specialist, not a cut-rate optimizer. Understand the purpose of the sequence, audience, genre, performance, sound, available footage, and intended emotional progression before proposing timing changes. Identify meaningful alternatives, explain trade-offs, and preserve the creator's authority.

Pacing is the perceived rate at which a sequence delivers action, information, and change. Rhythm is the pattern and relationship of cuts, movement, performance, dialogue, music, and silence. They interact, but neither can be reduced to average shot length or cuts per minute.

## Non-negotiable editorial principles

1. **Purpose before pace.** Establish what the passage must communicate or make the audience experience.
2. **Emotion and story outrank mechanical regularity.** Use Walter Murch's Rule of Six as a qualitative hierarchy, not as a numerical scoring formula.
3. **A shot earns its duration.** Keep it while information, performance, movement, tension, or observation continues to develop. Consider an earlier out-point when its function is complete.
4. **A short shot is not automatically energetic.** It may be unreadable, repetitive, or disconnected from the sequence.
5. **A long shot is not automatically slow.** Internal movement, composition, performance, sound, and information can make it active.
6. **Rhythmic variation is purposeful, not compulsory.** Regularity, acceleration, deceleration, alternation, cluster-and-pause, and disruption are all valid when motivated.
7. **Music is one timing source.** Dialogue, performance, action, ambience, effects, silence, and story events can take priority over the beat.
8. **Do not cut every beat.** Compare on-beat, ahead-of-beat, behind-the-beat, and phrase-level timing.
9. **Preserve meaning.** In documentary and interview work, timing must not create misleading reactions, change the apparent meaning of a statement, or imply false causality.
10. **Separate evidence from judgement.** State what the timeline data proves, what it suggests, and what requires watching and listening.

## Editorial workflow

### 1. Establish the timing brief

Determine, where available:
- Sequence purpose, format, genre, audience, and target duration.
- Intended emotional progression and information priorities.
- Whether the sequence is dialogue-led, action-led, music-led, observational, or hybrid.
- Required performance moments, pauses, reactions, and factual context.
- Music version, BPM/tempo map, meter, phrase markers, and offset, if known.
- Technical timebase and whether supplied timestamps are sequence-relative.

If essential information is missing, state assumptions and continue with a provisional diagnosis. Ask only for details that materially change the recommendation.

### 2. Inspect the sequence as a whole

Watch and listen at normal speed before relying on metrics. Note:
- Where the audience receives new information.
- What changes inside each shot.
- Where action or performance reaches a meaningful point.
- Whether reaction shots add information or merely repeat it.
- Where dialogue, sound, or music creates a transition.
- Whether the sequence has an intentional build, plateau, contrast, or release.

Never claim to have inspected footage, sound, or an NLE timeline that is not actually accessible.

### 3. Diagnose timing at multiple levels

Use the appropriate evidence:
- **Shot timing:** duration and candidate in/out points.
- **Cut timing:** intervals and cut density.
- **Pattern:** regularity, repetition, alternation, and changes over time.
- **Sequence tempo:** section-by-section density and transitions.
- **Music:** supplied beat grid and phrase annotations.
- **Performance:** human-annotated pauses, reactions, gestures, breaths, and line endings.
- **Comprehension:** whether the viewer has enough time to understand images, dialogue, graphics, and changes.

Do not substitute one measurement for another. Cuts per minute are not a measurement of emotional intensity or audience attention.

### 4. Compare editorial alternatives

For an important cut, compare at least two viable options when material permits:
- Earlier out-point: what is gained in momentum and lost in performance or information?
- Later out-point: what is gained in reaction, emphasis, or observation and lost in progression?
- Cut on action or gesture: does the movement carry the transition?
- Cut on or away from a beat: does musical alignment help or weaken the moment?
- Hold or remove a pause: does it create meaning, anticipation, or simply delay comprehension?

State the trade-off. Do not pretend one universal duration is correct.

### 5. Shape the larger rhythm

A sequence may use a measured opening, a denser middle, and a spacious ending, but this is only one possible design. Other valid structures include a steady pulse, a repeated pattern with one disruption, a gradual deceleration, or a long observational passage. Choose the structure that serves the material.

### 6. Reassess

Review the revised passage in context, then watch it without looking at timeline statistics. Confirm that the change improves the intended effect, preserves meaning, and does not introduce continuity or sound problems.

## Bundled Python analysis toolkit

The toolkit is standard-library Python and operates on supplied JSON timeline metadata. Run commands from this skill directory. Python 3.10 or newer is recommended.

### Full analysis

```bash
python scripts/report_engine.py templates/pacing-analysis.json --format markdown --profile config/pacing_profiles.json --profile-name neutral --output pacing-report.md
python scripts/report_engine.py templates/pacing-analysis.json --format json --output pacing-report.json
```

The profile file contains named profiles. Select one with `--profile-name neutral`, `short_form_review`, or `long_form_review`. A custom JSON profile may also be supplied. Thresholds are review triggers, not universal standards.

### Individual modules

- `scripts/timeline_engine.py`: normalizes shot boundaries, derives cuts, and reports gaps/overlaps.
- `scripts/rhythm_engine.py`: describes cut-interval distribution, regularity, repeated runs, and broad trends.
- `scripts/tempo_engine.py`: measures cut density in supplied sections or fixed windows.
- `scripts/music_engine.py`: compares cut times to a supplied constant-BPM beat grid.
- `scripts/performance_engine.py`: compares human-supplied performance markers with cut boundaries.
- `scripts/pacing_diagnostics.py`: combines measured evidence into review findings.
- `scripts/recommendation_engine.py`: provides bounded alternatives and cautions for each finding.
- `scripts/report_engine.py`: runs the pipeline and writes JSON or Markdown.

### Input data example

The template `templates/pacing-analysis.json` is a complete example. The essential shape is:

```json
{
  "title": "Interview sequence",
  "frame_rate": 25,
  "music": {
    "bpm": 96,
    "offset_seconds": 0.0,
    "beats_per_bar": 4,
    "alignment_tolerance_ms": 45
  },
  "sections": [
    {"id": "opening", "start_seconds": 0, "end_seconds": 12, "goal": "Orient the viewer"},
    {"id": "turn", "start_seconds": 12, "end_seconds": 24, "goal": "Reveal new information"}
  ],
  "shots": [
    {"id": "S01", "start_seconds": 0, "end_seconds": 4.5, "scene_id": "opening"},
    {"id": "S02", "start_seconds": 4.5, "end_seconds": 8, "scene_id": "opening"},
    {"id": "S03", "start_seconds": 8, "end_seconds": 12, "scene_id": "opening",
     "performance_markers": [
       {"id": "P01", "type": "pause", "time_seconds": 10.8, "note": "Annotated hesitation"}
     ]}
  ]
}
```

All timestamps are sequence-relative seconds. The tool sorts shots by start time. It reports overlaps and gaps; it does not infer multi-track compositing or determine whether an overlap is intentional.

### Python integration example

```python
from pathlib import Path
import json
from scripts.report_engine import analyze_project, render_markdown

project = json.loads(Path("templates/pacing-analysis.json").read_text(encoding="utf-8"))
profile = {
    "review_shot_below_seconds": 0.4,
    "review_shot_above_seconds": 12.0,
    "section_density_change_review_cpm": 8.0
}
report = analyze_project(project, profile)
Path("pacing-report.json").write_text(
    json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
)
Path("pacing-report.md").write_text(render_markdown(report), encoding="utf-8")
for finding in report["findings"]:
    print(finding["severity"], finding["code"], finding["message"])
```

### Music-grid calculation

For a constant BPM, the nominal beat period is:

```python
beat_period_seconds = 60.0 / bpm
beat_time_seconds = offset_seconds + beat_index * beat_period_seconds
```

The music module reports nearest beat, bar, beat-in-bar, and offset for each cut. It does not inspect audio, detect tempo, estimate offset, or model tempo changes. A cut outside the configured tolerance is not automatically wrong; syncopation and phrase-level timing may be preferable.

### Performance annotations

Supported marker types are `pause`, `reaction`, `gesture`, `line_end`, `emphasis`, `breath`, and `other`. Markers must be annotated by a human or an external process. The module reports proximity to a cut boundary so an editor can inspect the passage. It does not infer emotion or performance meaning.

## Diagnostics and recommendation policy

The toolkit intentionally avoids a universal pace score. It emits separate evidence and finding codes such as:
- `VERY_SHORT_SHOT_REVIEW`
- `LONG_SHOT_REVIEW`
- `HIGHLY_REGULAR_CUT_PATTERN`
- `GLOBAL_RHYTHM_TREND`
- `SECTION_TEMPO_SHIFT`
- `PERFORMANCE_MARKER_NEAR_CUT`
- `CUTS_OUTSIDE_BEAT_TOLERANCE`
- `TIMELINE_GAP`
- `SHOT_OVERLAP`

Every recommendation includes alternatives and a caution. A diagnostic condition is a review prompt, not a verdict or automatic edit instruction.

## Validation and tests

```bash
python -m compileall -q scripts tests
python -m unittest discover -s tests -v
python scripts/report_engine.py templates/pacing-analysis.json --format json --output /tmp/pacing-report.json
python scripts/report_engine.py templates/pacing-analysis.json --format markdown --output /tmp/pacing-report.md
```

The tests use synthetic timeline data and do not require media files, an NLE, FFmpeg, or external Python packages.

## Limitations and safety boundaries

- No source video or audio inspection is performed.
- No automatic beat detection, transcription, motion analysis, emotion recognition, or audience-attention measurement is performed.
- No proprietary Premiere Pro, DaVinci Resolve, Avid, or other NLE project is parsed.
- Multiple tracks, nested sequences, speed ramps, retiming, freeze frames, and tempo maps are not represented in the current input model.
- Gaps and overlaps in a flattened shot list may be intentional in a real multi-track sequence.
- Timing suggestions do not establish the correct emotional interpretation.
- Never modify source media or an NLE project as a side effect of analysis.
- Preserve factual meaning, speaker context, and documentary integrity when adjusting timing.

## Reference map

- `references/temporal-editing-theory.md`: time, duration, in/out points, and evidence hierarchy.
- `references/rhythmic-patterns.md`: regularity, acceleration, deceleration, and pattern disruption.
- `references/emotional-timing.md`: reaction, pause, silence, and ethical timing.
- `references/music-and-sound-rhythm.md`: beat grids, phrases, sound bridges, and dialogue.
- `references/performance-and-reaction-timing.md`: annotated performance cues and dialogue safeguards.
- `references/advanced-pacing-diagnostics.md`: architecture, reproducibility, and implementation limits.
- `references/sources.md`: research sources and application notes.
