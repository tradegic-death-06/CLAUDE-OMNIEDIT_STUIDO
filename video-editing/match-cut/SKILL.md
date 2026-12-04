---
name: match-cut
description: Compare adjacent shots for annotated graphic, compositional, action, subject, eyeline, colour, conceptual, and audio correspondence. Use when evaluating or designing a match cut.
---
# Match Cut — Advanced Editorial Intelligence

## Editorial taxonomy

A match cut links adjacent shots through a meaningful correspondence. It can preserve perceptual continuity or create conspicuous thematic juxtaposition. Keep these dimensions distinct:
- **Graphic/form:** shape, contour, geometry and visual mass.
- **Composition:** framing, subject placement, scale, balance and spatial layout.
- **Match on action:** aligned movement phase; often discussed alongside match cuts but also treated as a separate continuity device.
- **Subject/object:** recurring identity or deliberately related subject class.
- **Eyeline:** gaze vector and/or target relationship; not synonymous with POV or shot/reverse-shot.
- **Colour:** dominant palette correspondence.
- **Directional:** screen direction and movement vectors.
- **Conceptual/associative:** human-annotated thematic or semantic relationship; never infer symbolism from labels.
- **Audio:** sonic motif, timbre/rhythm or source correspondence. Not equivalent to J/L cuts, which describe audio-picture timing offsets.

A match can be seamless or deliberately disruptive. High similarity is not inherently better.

## Workflow

1. Order shots exactly as edited; identify each candidate boundary.
2. Annotate verified features: IDs, normalized centre/scale, shape tags, palette, action phase, motion/gaze vectors, framing, semantic tags and audio motifs.
3. Flag intentional contrast and record the editorial purpose.
4. Run a named scoring profile; inspect per-dimension scores, confidence and reason codes.
5. Compare the aggregate with critical dimensions. Never allow a weighted score to conceal a key mismatch.
6. Review action frame-by-frame; verify eyeline geography, screen direction and the 180-degree axis in playback.
7. Audition audio in context. Audio motif correspondence is not proof of a valid sound bridge.
8. Generate JSON/Markdown reports and make the final editorial decision by human review.

## Input contract

Canonical input: `templates/match-cut-analysis.json`.
Top level: non-empty `title`, at least two ordered `shots`, optional `context` and positive `frame_rate`.
Each shot requires a unique `id`; optional `label`, non-negative `time_seconds`, `features` and `intentional_contrast`.

Feature annotations:
- `shape_tags`, `subject_ids`, `semantic_tags`, `audio_motifs`: arrays of non-empty strings.
- `center`: normalized [x,y] pair in 0..1; `scale`: normalized 0..1.
- `dominant_colours`: #RRGGBB values.
- `action_phase`: normalized 0..1.
- `motion_vector`, `eyeline_vector`: numeric [x,y] pairs.
- `eyeline_target`, `framing`: explicit labels.
- `composition`: optional numeric descriptor map, values 0..1.

Unknown data is omitted, not treated as a mismatch or zero. Do not fabricate annotations.

## Scoring

Every dimension returns a bounded 0..1 score, status, evidence and reason code. Tag sets use Jaccard similarity. Numeric values use tolerance-based similarity; centres use normalized distance; vectors use angular similarity; colours use nearest RGB palette distance. Eyeline can use vector and/or target labels.

Aggregate = weighted mean of available dimensions only. Confidence = represented configured weight / total configured weight. Missing dimensions therefore do not lower the score, but reduce confidence. Profiles in `config/match-cut-profiles.json` adjust emphasis:
- `balanced`: general correspondence.
- `strict_continuity`: action, eyeline and direction.
- `expressive_match`: graphic, composition and conceptual association.
- `audio_led`: audio motif correspondence.

Profiles are editorial priorities, not objective standards.

## Python toolkit

```bash
python -m scripts.report_engine templates/match-cut-analysis.json --settings config/match-cut-profiles.json --profile balanced --format json --output report.json
python -m scripts.report_engine templates/match-cut-analysis.json --settings config/match-cut-profiles.json --format markdown --output report.md
python -m unittest discover -s tests -v
python -m compileall -q scripts tests
```

Programmatic use:
```python
import json
from pathlib import Path
from scripts.match_engine import analyze_sequence

sequence=json.loads(Path("templates/match-cut-analysis.json").read_text())
profiles=json.loads(Path("config/match-cut-profiles.json").read_text())
report=analyze_sequence(sequence, profiles, "balanced")
for candidate in report["candidates"]:
    print(candidate["boundary"], candidate["overall_score"], candidate["confidence"])
    for name, result in candidate["dimensions"].items():
        print(name, result["status"], result["score"], result["reason_code"])
```

Annotation example:
```json
{"id":"SHOT_B","features":{"shape_tags":["circle","radial"],"center":[0.5,0.48],"scale":0.32,"dominant_colours":["#D98B35"],"action_phase":0.52,"motion_vector":[1,0],"subject_ids":["wheel_B"],"eyeline_target":"clock","semantic_tags":["time"],"audio_motifs":["metallic_tick"]}}
```

## Diagnostics

- `LOW_EVIDENCE_COVERAGE`: insufficient configured feature weight is annotated.
- `WEAK_MATCH` / `STRONG_MATCH`: aggregate below/above profile thresholds.
- `ACTION_PHASE_MISMATCH`: annotated phases differ.
- `DIRECTION_REVERSAL`: movement vectors oppose.
- `EYELINE_TARGET_CHANGE`: annotated targets differ.
- `SUBJECT_ID_CHANGE`: subject identity differs; may be intentional.
- `INTENTIONAL_CONTRAST`: mismatch may be purposeful.
- `MISSING_FEATURES`: unavailable dimensions excluded from aggregate.

## Limits

No raw media is decoded or inspected. Metadata quality governs score quality. Semantic meaning and intent require human annotation. The tool cannot validate screen geography, axis, performance timing, lens distortion, motion blur, colour management, sound perspective or the surrounding sequence. Findings are review prompts, never automatic edit instructions.


## Python package installation

Distribution: `match-cut`; import package: `match_cut`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
