# Smash Cut

An explainable Python toolkit for evaluating abrupt editorial transitions from annotated shot metadata. It scores tonal, audio, visual, pacing, emotional, and narrative contrast, then emits JSON or Markdown reports.

## Quick start

```bash
python -m scripts.smash_cut_engine templates/smash-cut-analysis.json --format json
python -m unittest discover -s tests -v
```

Python 3.10+; standard library only. See [SKILL.md](SKILL.md) for the input contract, scoring model, editorial workflow, and limitations.
