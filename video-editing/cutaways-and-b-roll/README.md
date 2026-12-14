# Cutaways and B-Roll (2.0)

Plans cutaways and B-roll from structured A-roll and asset metadata. It decides where inserts go (windows that straddle jump cuts and splice points), ranks candidates, blocks footage that must not be used (allegations, restricted rights, watermarks), and reports coverage gaps with the kind of shot to source next. Metadata only: it does not watch video.

## What 2.0 changes

- Windows cover edit points with a lead and tail, instead of one 1.5 to 5 s box at the first edit point.
- The profile hold range is honoured. The 1.0 duration code reduced to `min(high, source)` and ignored the low bound.
- Missing continuity or provenance data no longer scores as full agreement; it lowers confidence.
- An integrity gate blocks, rather than only warns, on allegations without verified actual footage, restricted rights and watermarks.
- Strict input validation: unknown fields, booleans and numeric strings are rejected; overlapping A-roll is an error.
- Variety is evaluated in timeline order; reusing a clip inside the reuse gap is a conflict.
- Findings with severities and `--fail-on`; treatments; confidence; stemmed relevance with optional synonyms.

Breaking: `claim_type` now takes `none`, `general`, `specific_event`, `allegation`; `illustrative_only` and `reconstruction` flags became `footage_kind`; `--profile-dir` became `--profiles FILE`; the report shape changed (`schema_version` 2.0).

## Quick start

```bash
python -m pip install -e ../../common && python -m pip install -e .
python -m cutaways_broll.cli examples/coffee_production.json --format markdown
python -m cutaways_broll.cli examples/unsupported_claim.json --fail-on error   # exits 1
```

Tests: `python -m pip install -e .[test] && python -m pytest tests`.

See `SKILL.md` for the contract and scoring, `references/` for editing practice, calibration and sources, `schemas/` for input and report, `config/broll-profiles.json` for profiles.
