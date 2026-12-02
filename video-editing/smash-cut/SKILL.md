---
name: smash-cut
version: 1.0.0
description: Analyse abrupt editorial transitions through explainable tonal, emotional, visual, audio, pacing, and narrative contrast.
---

# Smash Cut

A smash cut is an abrupt cut whose impact comes from meaningful contrast between adjoining shots or sequences. It is not synonymous with fast cutting. It may move from quiet to loud, loud to silence, calm to chaotic, serious to comic, intimate to expansive, or one narrative expectation to its reversal. Audio discontinuity is optional: visual, tonal, emotional, or narrative contrast can carry the transition without a sound shock.

This skill assesses annotated shot sequences; it does not inspect raw footage, infer a performer's emotion, or predict audience response with certainty.

## Workflow
1. Define the intended effect: surprise, comic reversal, tension, fear, relief, absurdity, or emotional rupture.
2. Collect chronological shot boundaries and annotations.
3. Validate unique IDs, durations, ordering, numeric ranges, and labels.
4. Evaluate tonal/contextual, audio/silence, visual, pacing/energy, emotional, and narrative contrast.
5. Inspect component scores and reason codes; never present the aggregate as objective artistic quality.
6. Compare alternate cut positions and assess readability, motivation, performance timing, dialogue, and continuity.
7. Review the transition in context in the NLE.

## Input contract
A JSON object must contain at least two chronologically ordered, non-overlapping shots. Each shot requires unique non-empty `id`, numeric `start`, and numeric `end` in seconds. Optional fields: `mood`, `tone`, `context`, `emotion`, `energy`, `shot_scale`, `framing`, `colour`, `composition`, `sound_state`, `loudness_db`, `narrative_function`, and `annotation_confidence` (0–1). Loudness values must use the same measurement convention throughout. Do not mix sample peak, integrated LUFS, and arbitrary meter readings.

Supported human-authored emotion labels: anger, fear, joy, sadness, surprise, disgust, calm, tension, humour, absurdity, seriousness, neutral. These are editorial notes, not automated emotion recognition.

## CLI
```bash
python -m scripts.smash_cut_engine templates/smash-cut-analysis.json --format json
python -m scripts.smash_cut_engine templates/smash-cut-analysis.json --format markdown --output report.md
```

Custom profile:
```json
{"smash_cut_threshold":55,"weights":{"tonal":0.18,"audio":0.18,"visual":0.16,"pacing":0.14,"emotion":0.18,"narrative":0.16}}
```

Python integration:
```python
import json
from pathlib import Path
from scripts.smash_cut_engine import analyze, markdown_report
sequence=json.loads(Path('templates/smash-cut-analysis.json').read_text())
report=analyze(sequence, {'smash_cut_threshold':52,'weights':{'tonal':.18,'audio':.20,'visual':.16,'pacing':.12,'emotion':.18,'narrative':.16}})
Path('report.md').write_text(markdown_report(report))
```

## Scoring
Dimensions are normalised to 0–1 and combined with configurable weights. Defaults: tonal 18%, audio 18%, visual 16%, pacing 14%, emotion 18%, narrative 16%; threshold 55/100. These are transparent editorial heuristics, not empirically calibrated audience-response probabilities. Confidence reflects annotation coverage and supplied confidence values; it is not confidence that the cut will succeed.

- Strong candidate: clear contrast signal; review motivation and timing.
- Moderate candidate: compare with a conventional cut and alternate timing.
- Weak candidate: little annotated contrast; do not force abruptness.
- Insufficient annotation: add metadata before relying on the score.

## Quality gates
Check motivation, setup/payoff, legibility, sound control, dialogue intelligibility, performance timing, repetition, and accessibility. Do not rely solely on a sudden loudness spike for impact.

A smash cut describes abrupt editorial contrast. J-cuts and L-cuts describe audio-picture timing offsets; the concepts are independent and can coexist. A match cut uses perceptible correspondence across a cut; a sequence may combine correspondence with abrupt contrast.

## Limitations
The tool does not decode media, measure waveforms, detect scene boundaries, classify faces or emotions, or make timeline edits. Supply measured or human-annotated metadata and verify recommendations in the NLE. Scores are prompts for review, not scientific measurements of audience emotion or artistic quality.
