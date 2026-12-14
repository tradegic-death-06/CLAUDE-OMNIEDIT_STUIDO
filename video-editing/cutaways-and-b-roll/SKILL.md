---
name: cutaways-and-b-roll
version: 2.0.0
description: Plan cutaways and B-roll from supplied A-roll and asset metadata. Plans insert windows that straddle edit points, scores candidates, gates unsafe footage (allegations, rights, watermarks), and reports gaps, treatments and confidence. Use when choosing supporting footage, covering jump cuts or auditing B-roll coverage.
---
# Cutaways and B-Roll

<!-- import_package: cutaways_broll -->

## Purpose

B-roll is supporting footage that adds context, action, detail or atmosphere. A cutaway is a temporary departure from the primary subject, most often used to hide a splice in the A-roll such as a jump cut in an interview. They are different jobs: B-roll answers "what should the viewer see while this is said", a cutaway answers "how do I leave the speaker without a visible cut". This skill turns structured A-roll and asset metadata into a concrete insert plan: where each insert starts and ends on the timeline, which source range to use, why it was chosen, what must be disclosed, and where no usable footage exists. It reads metadata only; it cannot watch footage.

## Editorial workflow

1. Mark each A-roll segment with its topic, the visual need (`need_type`), subjects, place, any edit points (jump cuts or splices) and a claim level: `none`, `general`, `specific_event` or `allegation`. Mark a moment `protected` when the editor must stay on the speaker, such as an emotional reaction.
2. Plan insert windows. An edit point gets a window that starts `edit_lead` seconds before it and ends `edit_tail` seconds after it (documentary 0.5 s and 0.8 s, fast_paced 0.25 s and 0.35 s), so the cut is never visible. Points close enough share one window. Segments without edit points get windows spaced so no stretch of A-roll runs longer than `max_uncovered_seconds` (20 s default, 6 s fast_paced).
3. Run the integrity gate for every asset and window. An allegation is only illustrated by verified actual or archive footage. Restricted rights and burned-in watermarks are always blocked.
4. Score survivors on seven components, then pick in timeline order so variety reflects what is already on the timeline.
5. Read the findings, then fix gaps by shooting, sourcing or rewording rather than lowering thresholds.

## Input contract

Top level: `project`, `a_roll`, `b_roll` only; unknown fields anywhere are rejected. Numbers must be real numbers (no booleans, no numeric strings). Segment times are timeline seconds, must not overlap, and `edit_points` must lie inside the segment. Asset `duration` is positive, `usable_in` and `usable_out` stay inside it, and `source_in` and `source_out` need `source_file`. Enumerations: `need_type` (7 values and `unspecified`), `purpose` (6), `shot_type` (9), `footage_kind` (`actual`, `archive`, `stock`, `reconstruction`, `ai_generated`), `defects` (7, including `watermark`), `rights` (`cleared`, `unknown`, `restricted`). Optional `project.synonyms` (for example `{"harvest": ["pick", "gather"]}`) and `project.settings` (any profile number) are validated like the rest. Missing optional data is never counted as agreement: it is dropped from the score and lowers confidence. See `schemas/project.schema.json`.

## Executable implementation

```python
import json
from cutaways_broll import analyze_project
from cutaways_broll.report_engine import to_markdown

report = analyze_project(json.load(open("examples/coffee_production.json")))
print(to_markdown(report))
for insert in report["timeline"]:
    print(insert["start"], insert["end"], insert["asset_id"], insert["grade"])
```

```bash
python -m cutaways_broll.cli INPUT.json --format markdown --output plan.md
python -m cutaways_broll.cli INPUT.json --fail-on error      # exit 1 if any error finding
python -m cutaways_broll.cli INPUT.json --profiles my-profiles.json
```

Exit codes: 0 success, 1 when `--fail-on` triggers, 2 for invalid input. Profiles live in `config/broll-profiles.json` and are built into the package (a test keeps the two equal).

### Scoring and confidence

Seven components, each 0 to 1, weighted by profile (default profile): relevance .30 (stemmed word overlap of topic, visual need and subjects with asset description, tags, actions and subjects; an exact topic match floors it at .9), purpose fit .18 (how well the asset's declared purpose serves the need, with a 0.8 factor when the shot type is unusual for it), continuity .12 (location, time of day, opposite screen direction, continuity group; only fields both sides supply), provenance .12 (footage kind and verification), variety .10 (same shot type as the previous insert 0.6, third in a row 0.2, same clip reused later 0.5), hold fit .10 (usable length divided by window length, 0 below half) and technical .08 (quality minus 0.15 per defect).

The score is the weighted mean of components that have data, times 100. Confidence is the share of weight that had data. A critical component under `critical_floor` (0.25) for `relevance` or `hold_fit` caps the score below `minimum_score`, so a clip that does not fit its window cannot win on polish. Reusing a clip within `reuse_gap_seconds` (30 s default) is also a critical conflict. Grades: strong at 75 or more, usable at `minimum_score` (50 default, 55 documentary) or more, otherwise weak. A segment is `covered` when every window is filled at or above `coverage_threshold` (60), `thin` below it, `partial` when some windows are empty.

## Editorial review and safeguards

- Allegation claims accept only `actual` or `archive` footage with `verified_context: true`; anything else is blocked, not warned, and the window becomes an error-level gap.
- A specific-event claim over stock, reconstruction or AI footage is allowed with a disclosure treatment, for example labelling the shot as stock footage. Unverified context adds a verify treatment.
- `verified_context`, `footage_kind` and `rights` are the editor's own statements; the tool never checks them.
- A window with an edit point must cover every point. If the clip is shorter than the window the plan says so and raises an `edit_point_uncovered` error.
- Treat all thresholds as uncalibrated working defaults; see `references/calibration.md` before relying on them.
- Read `findings` in this order: errors, warnings, then info.

## Limitations

Metadata only: no frames, audio or speech are analysed. Relevance is lexical, so a clip described with different words scores low unless synonyms are supplied. Duplicate detection compares metadata and declared source ranges, not pixels. Selection is greedy in timeline order and can be locally suboptimal. Placements are seconds on the A-roll timeline and need confirming in the NLE.

## Python package installation

The distribution is `cutaways-and-b-roll` and the import package is `cutaways_broll`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
