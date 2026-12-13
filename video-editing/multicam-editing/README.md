# Multicam Editing

Distribution: `multicam-editing`; Python import package: `multicam_editing`.

Analyses a multicamera programme from supplied annotations: for every angle switch it scores sync, speaker coverage, the 30 and 180 degree rules, eyeline, hold, camera match, audio and footage availability, then prescribes numbered fixes (resync window, replacement angle, grade shift, crossfade) and flags programme-level problems (late speaker changes, ping-pong, drift, angle overuse).

```bash
python -m pip install -e .
python -m multicam_editing templates/multicam-analysis.json --format markdown
python -m pytest tests -q
```

No dependencies beyond the standard library. The skill reads annotations, not footage; see `SKILL.md` for the contract, scoring and limits, and `references/` for background and calibration.
