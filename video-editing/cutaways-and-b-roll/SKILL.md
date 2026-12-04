---
name: cutaways-and-b-roll
description: Plan and assess cutaways and B-roll using supplied A-roll and asset metadata, including relevance, continuity, coverage, integrity, placement, and reporting. Use when selecting supporting footage or auditing B-roll coverage.
---
# Operational Skill: Cutaways and B-Roll

## Mission

Convert structured A-roll and supporting-footage metadata into explainable editorial recommendations. The skill is a planning and decision-support engine; it is not an NLE automation system or a video-understanding model.

## Operational sequence

1. Read project metadata and select one supported profile.
2. Validate unique A-roll segment IDs, positive intervals, in-range edit points, unique asset IDs and positive source durations.
3. Normalize supplied asset tags, topics, subjects, actions and purpose labels.
4. Compare each asset with each A-roll segment using narrative relevance, purpose fit, continuity, information value, diversity, duration fit and technical usability.
5. Apply profile weights and thresholds; retain the strongest candidates per segment.
6. Produce timeline placement suggestions clamped to both segment bounds and source duration.
7. Run the integrity gate and preserve warnings for unverified, illustrative or reconstructed footage.
8. Identify coverage gaps, edit-point coverage, potential metadata duplicates and unused assets.
9. Export JSON for downstream processing or Markdown for editorial review.
10. Inspect warnings manually before treating any supporting footage as factual evidence.

## Executable API example

```python
import json
from pathlib import Path
from cutaways_broll import analyze_project
from cutaways_broll.report_engine import to_json, to_markdown

source = Path("examples/coffee_production.json")
project = json.loads(source.read_text(encoding="utf-8"))
report = analyze_project(project)
Path("editorial_report.json").write_text(to_json(report), encoding="utf-8")
Path("editorial_report.md").write_text(to_markdown(report), encoding="utf-8")
assert report["summary"]["recommendation_count"] >= 0
```

## Executable JSON input pattern

```json
{
  "project": {"title": "Interview package", "profile": "interview"},
  "a_roll": [{
    "segment_id": "INT-01",
    "start": 0,
    "end": 18,
    "topic": "restoration process",
    "visual_need": "show the work being described",
    "need_type": "show_process",
    "location": "workshop",
    "edit_points": [7, 13]
  }],
  "b_roll": [{
    "asset_id": "ROLL-001",
    "description": "Technician restoring a wooden chair",
    "subjects": ["technician", "chair"],
    "actions": ["restoring", "sanding"],
    "topics": ["restoration process"],
    "location": "workshop",
    "shot_type": "medium",
    "duration": 11,
    "purpose": ["action_coverage", "explanatory"],
    "verified_context": true,
    "technical_quality": 0.9
  }]
}
```

## CLI

```bash
python -m cutaways_broll.cli INPUT.json --format json --output report.json
python -m cutaways_broll.cli INPUT.json --format markdown --output report.md
```

## Editorial rules

- Do not equate B-roll with cutaways: classify the job each shot performs.
- Do not use a high score to override factual integrity warnings.
- Generic illustrative footage must not be represented as footage of the actual event without appropriate disclosure.
- A `verified_context` flag is not proof; it is only supplied metadata.
- Placement times are seconds on the project timeline and require human review in the NLE.
- Duplicate detection is metadata fingerprinting, not media-file deduplication.

## Runtime constraints

Python 3.10+. Runtime implementation uses only the standard library. Optional tests use pytest and jsonschema.


## Python package installation

The distribution is `cutaways-and-b-roll` and the import package is `cutaways_broll`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
