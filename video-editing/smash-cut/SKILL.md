---
name: smash-cut
version: 1.1.0
description: Analyse abrupt editorial transitions through explainable tonal, emotional, visual, audio, pacing, and narrative contrast.
---

# Smash Cut

A smash cut is an abrupt cut whose impact comes from meaningful contrast between adjoining shots or sequences. It is not synonymous with fast cutting. It may move from quiet to loud, loud to silence, calm to chaotic, serious to comic, intimate to expansive, or one narrative expectation to its reversal. Audio discontinuity is optional: visual, tonal, emotional, or narrative contrast can carry the transition without a sound shock.

This skill analyses supplied shot annotations and measurements. It does not decode footage, measure a waveform, infer emotion, or predict audience response.

## Editorial workflow

1. Define the intended audience effect: surprise, comic reversal, tension, fear, relief, absurdity, or emotional rupture.
2. Record shot boundaries and annotate relevant visual, audio, tonal, emotional, and narrative attributes.
3. Validate chronological order, non-overlap, unique IDs, units, ranges, and labels.
4. Inspect component breakdown, reasons, confidence, and diagnostics—not only the aggregate score.
5. Compare a straight cut and alternate cut points; check performance timing, readability, sound level, dialogue, continuity, and accessibility.
6. Review in the NLE in full scene context. Treat the report as decision support, not an automated edit decision.

## Input contract

The input is a JSON object with at least two chronologically ordered, non-overlapping shots. Each shot requires unique non-empty `id`, finite numeric `start` and `end` in seconds, with `end > start`. Optional fields:

- Tonal/contextual: `mood`, `tone`, `context`.
- Human-authored emotional annotation: `emotion` (anger, fear, joy, sadness, surprise, disgust, calm, tension, humour, absurdity, seriousness, neutral), `intended_impact`.
- Visual: `shot_scale`, `framing`, `colour`, `composition`, `visual_motif`, `brightness`, `visual_density`.
- Audio: `sound_state`, `loudness_db`, `audio_intensity`, `audio_motif`, `pause_before`.
- Rhythm/narrative: `energy`, `rhythm_rate`, `rhythm_pattern`, `narrative_function`.
- Reliability: `annotation_confidence` from 0 to 1 and optional `annotations` object.

`brightness` and `visual_density` are normalised 0–1 annotations. Loudness readings must use one consistent measurement convention; do not mix sample peak, integrated LUFS, and arbitrary meter readings. Audio silence and loudness are compared only when supplied.

## CLI

```bash
python -m scripts.smash_cut_engine templates/smash-cut-analysis.json --format json
python -m scripts.smash_cut_engine templates/smash-cut-analysis.json --profile-name trailer --format markdown --output report.md
```

Use a custom profile JSON with `--profile custom-profile.json`, or select `balanced|comedy|drama|trailer` using `--profile-name`. To use another catalogue, pass `--profiles-config path/to/profiles.json`.

## Python API

```python
import json
from pathlib import Path
from scripts.smash_cut_engine import analyze, markdown_report

sequence = json.loads(Path("templates/smash-cut-analysis.json").read_text())
profile = {
    "smash_cut_threshold": 52,
    "weights": {"tonal": .18, "audio": .20, "visual": .16,
                "pacing": .12, "emotion": .18, "narrative": .16},
    "timing_offsets": [-.25, 0, .25]
}
report = analyze(sequence, profile)
Path("report.md").write_text(markdown_report(report))
```

## Scoring and confidence

Each component is normalised to 0–1. The weighted mean is scaled to 0–100. Default weights: tonal 18%, audio 18%, visual 16%, pacing 14%, emotion 18%, narrative 16%; default threshold 55. Profiles change weights and threshold for broad editorial priorities. These are transparent heuristics, not calibrated audience-response probabilities.

Confidence is an annotation-coverage indicator multiplied by the lower supplied annotation-confidence value of the adjacent shots. It is not confidence that a cut will succeed. Sparse annotations can produce `insufficient_annotation` even where the provisional score is high.

- `strong_candidate`: score meets the configured threshold.
- `moderate_candidate`: score is at least 65% of the threshold.
- `weak_candidate`: lower contrast signal.
- `insufficient_annotation`: annotation confidence is below 0.25.

Reports include component values, reason codes, diagnostic warnings, recommendations, and cut-time alternatives constrained to the outgoing shot. Timing alternatives are seconds-based suggestions; conform them to sequence frame rate and source handles in the NLE.

## Editorial distinctions and quality gates

A smash cut describes abrupt editorial contrast. J-cuts and L-cuts describe audio-picture timing offsets; the concepts are independent and can coexist. A match cut uses perceptible correspondence across a cut; a sequence may combine correspondence with abrupt contrast.

Check motivation, setup/payoff, legibility, sound control, dialogue intelligibility, performance timing, repetition, and accessibility. Avoid relying on an excessive loudness spike as the sole source of impact.

## Limitations

The tool does not inspect raw media, decode waveforms, detect scene boundaries, classify faces or emotions, edit timelines, or guarantee audience response. Supply measured or human-annotated metadata and verify every recommendation in the NLE.


## Python package installation

Distribution: `smash-cut`; import package: `smash_cut`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
