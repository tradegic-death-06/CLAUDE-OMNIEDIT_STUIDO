# J-Cut and L-Cut — Advanced Editorial Intelligence

## Editorial objective
A split edit separates the picture edit from one or more audio edits. A J-cut occurs when audio associated with the incoming picture begins before the picture cut. An L-cut occurs when audio associated with the outgoing picture continues after the picture cut. A boundary may contain both, producing a combined J+L split edit.

Do not confuse an incoming/outgoing split edit with a generic sound bridge. A continuous ambience or music bed is not automatically a J- or L-cut. Association with the editorial shot matters.

## Editorial operating principles
1. Establish the dramatic function of the boundary before selecting an offset.
2. Preserve intelligibility, speaker intention, performance timing, factual meaning and source sync.
3. Analyse dialogue, ambience, music and effects separately.
4. Check acoustic perspective, room tone, stereo image, fades and track routing.
5. Use one sequence-relative timebase. Never mix source timecode with sequence time.
6. Treat metrics as evidence, not aesthetic verdicts. Playback is mandatory.
7. Prefer a straight cut when split timing adds no useful information.
8. Preserve deliberate discontinuity, silence and interruption where they serve the edit.

## J-cut: incoming audio leads
Incoming-associated audio begins before its picture appears. Uses include anticipation, off-screen dialogue, introducing a new location acoustically, motivated attention shifts and continuity across a scene boundary.

Review whether the lead gives context or reveals too much; whether the source is clear or intentionally ambiguous; whether the outgoing image remains meaningful; whether dialogue begins at a natural breath or word; and whether the new acoustic space is credible.

## L-cut: outgoing audio trails
Outgoing-associated audio continues after the picture changes. Uses include holding a speaker's line over a listener reaction, carrying narration over B-roll, allowing a thought to land and bridging a location transition.

Review whether the line is complete, the reaction is motivated, the outgoing sound remains relevant, new dialogue is masked, and the audio ends at a natural phrase, breath or deliberate interruption.

## Combined J+L
Both incoming-associated audio leads and outgoing-associated audio trails the same picture boundary. Inspect each layer separately. Simultaneous dialogue, ambience, music and effects may compete even when each timing decision is intentional. Crossfades, level automation and routing remain NLE/mix decisions.

## Audio categories
- Dialogue: words, speaker identity, sync, breaths, turn-taking and intelligibility.
- Ambience: acoustic perspective, room tone and environmental continuity.
- Music: phrase, harmony, rhythm, dynamics and scene association.
- Effects/Foley: causal timing, visual motivation, perspective and transient clarity.

## Data model
All timestamps are sequence-relative seconds. Picture clips have unique IDs and positive intervals. Audio segments have unique IDs, a picture-clip association, category, track and positive interval. Incoming-associated audio qualifies as J only if it spans the picture boundary and starts before it. Outgoing-associated audio qualifies as L only if it spans the boundary and ends after it.

Adjacent picture clips form a picture boundary only when the previous end equals the next start within tolerance. Gaps and overlaps are diagnosed separately, never silently converted to cuts. Audio segments can overlap across tracks. The engine reports temporal overlap, not masking or mix quality.

## Run the Python toolkit
Python 3.10+, standard library only. Run from this skill directory.
~~~bash
python scripts/report_engine.py templates/transition-analysis.json --format markdown --output report.md
python scripts/report_engine.py templates/transition-analysis.json --format json --output report.json
python -m compileall -q scripts tests
python -m unittest discover -s tests -v
~~~

### JSON example
~~~json
{
  "title": "Interview reaction edit",
  "picture_clips": [
    {"id": "A", "start_seconds": 0, "end_seconds": 8, "scene_id": "interview"},
    {"id": "B", "start_seconds": 8, "end_seconds": 15, "scene_id": "interview"}
  ],
  "audio_segments": [
    {"id": "A-dialogue", "clip_id": "A", "kind": "dialogue", "track": "DX1", "start_seconds": 0, "end_seconds": 9.2, "speaker_id": "speaker_a"},
    {"id": "B-dialogue", "clip_id": "B", "kind": "dialogue", "track": "DX2", "start_seconds": 7.4, "end_seconds": 15, "speaker_id": "speaker_b"}
  ]
}
~~~
At the 8-second boundary, incoming dialogue leads by 0.6 seconds and outgoing dialogue trails by 1.2 seconds: a combined J+L edit.

### Python API
~~~python
import json
from pathlib import Path
from scripts.report_engine import analyze_project, render_markdown
project = json.loads(Path("templates/transition-analysis.json").read_text(encoding="utf-8"))
report = analyze_project(project)
Path("report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
Path("report.md").write_text(render_markdown(report), encoding="utf-8")
for finding in report["findings"]:
    print(finding["severity"], finding["code"], finding["message"])
~~~

## Diagnostics
The engine classifies J_CUT, L_CUT, COMBINED_JL_CUT and STRAIGHT_CUT; flags picture gaps/overlaps, audio outside sequence, same-track and multi-dialogue overlap, speaker handoff, long lead/tail, very short offsets and scene-crossing audio.

Thresholds are configurable review triggers, not universal prescriptions. A long lead may be intentional; a short offset may be imperceptible at a given frame rate or mix level.

## Advanced workflow
1. Map picture boundaries and the story beat at each boundary.
2. Annotate each audio segment's editorial association, kind, track and speaker where known.
3. Generate the report; inspect classification and interval arithmetic.
4. Listen with picture, then audio-only; verify sync and intelligibility.
5. Review ambience and music separately for acoustic discontinuities.
6. Compare a straight-cut alternative where useful.
7. Adjust lead/tail timing while preserving performance and narrative intent.
8. Recheck the complete scene on headphones and ordinary playback speakers.
9. Confirm fades, automation, routing, sync and delivery loudness in the NLE.

## Limitations
No media decoding, waveform analysis, speech recognition, speaker identification, emotion inference, lip-sync verification, NLE project parsing, clip trimming, crossfade creation, gain automation or export. Audio overlap does not prove masking or phase problems. The model treats each audio segment as one continuous interval; real timelines may contain keyframes, fades, nested sequences and time remapping. Human playback review remains essential.

See references/sources.md for research sources and implementation rationale.
