# Smash Cut

A standard-library Python toolkit for evaluating abrupt editorial transitions from annotated shot metadata. It produces explainable tonal, audio, visual, pacing, emotional, and narrative contrast scores, confidence estimates, diagnostic codes, timing alternatives, and JSON/Markdown reports.

## Quick start

Run from this directory:

```bash
python -m scripts.smash_cut_engine templates/smash-cut-analysis.json --format json
python -m scripts.smash_cut_engine templates/smash-cut-analysis.json --profile-name comedy --format markdown --output report.md
python -m unittest discover -s tests -v
```

Python 3.10+; standard library only. No video/audio decoder or third-party dependency is required.

## Profiles

Built-in profiles: `balanced`, `comedy`, `drama`, and `trailer`. Use `--profile-name`; use `--profiles-config` for another profile catalogue. A standalone JSON profile object supplied with `--profile` takes precedence. All six weights must be finite, non-negative, and have a positive sum.

See [SKILL.md](SKILL.md) for the data contract, interpretation, and editorial workflow.


## Python package installation

Distribution: `smash-cut`; import package: `smash_cut`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
