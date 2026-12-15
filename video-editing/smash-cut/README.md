# Smash Cut

A standard-library Python toolkit that scores abrupt editorial transitions from annotated shot metadata. For every adjacent boundary it returns six contrast components (tonal, audio, visual, pacing, emotion, narrative), the dominant driver, a coverage-aware confidence, diagnostics, treatments and cut-time alternatives. For the whole sequence it warns about overuse, clustering and repeated drivers.

Version 2.0. Missing annotations are left out of the score and lower confidence; they are never counted as "no contrast". Contrast is graded (calm to chaotic scores higher than calm to serious), and the recommendation follows the active profile's threshold.

## Quick start

```bash
python -m scripts.smash_cut_engine templates/smash-cut-analysis.json --format markdown
python -m scripts.smash_cut_engine templates/smash-cut-analysis.json --profile-name comedy --fail-on warning
python -m pytest tests -q
```

Python 3.10 or newer, no third-party dependency to run (the tests use `pytest`; the schema tests also use `jsonschema`).

## Profiles

`balanced`, `comedy`, `drama` and `trailer` are built in and also listed in `config/smash-cut-profiles.json`. A profile sets the six weights, the strong-candidate threshold and the guides for setup and payoff length, loudness shock, strong cuts per minute and minimum spacing. Pass `--profile FILE` for your own object; any key you omit comes from `balanced`.

## More

[SKILL.md](SKILL.md) has the input contract, scoring rules, diagnostics and editorial safeguards. `references/` explains the craft, the scoring model, how to annotate and how to calibrate the numbers against your own work. [STATUS.md](STATUS.md) lists what is implemented and what is not.

## Python package installation

Distribution: `smash-cut`; import package: `smash_cut`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
