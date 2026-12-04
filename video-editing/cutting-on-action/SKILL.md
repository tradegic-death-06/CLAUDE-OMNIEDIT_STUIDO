---
name: cutting-on-action
description: Analyze metadata-annotated action events across adjacent shots and rank candidate cut points for movement continuity. Use when matching action phases, subject identity, position, direction, or velocity across a cut.
---
# Cutting on Action — Operational Skill

## Objective
Find and rank edit candidates between adjacent shots depicting the same continuous action. Analysis is metadata-driven: observations must share `action_id` and `subject_id`.

## Procedure
1. Obtain frame-accurate action observations from editorial annotation or a separate tracking pipeline.
2. Use consistent frame rate, coordinate system, velocity scale and subject identifiers.
3. Mark each observation with a supported action phase and zero-based frame.
4. Run the analyzer and inspect top-ranked candidates and diagnostics.
5. Review candidates in the NLE at full speed and frame-by-frame; consider performance, eyeline, screen direction, impact, sound and narrative intent.
6. Record the selected cut and why it was accepted or overridden.

## Executable Python example
```python
from cutting_on_action import analyze
project = {
    "project_id": "hand-reach", "frame_rate": 25,
    "shots": [
        {"shot_id": "wide", "duration_frames": 80, "action_events": [
            {"event_id": "w1", "action_id": "reach", "phase": "movement",
             "frame": 32, "position": [0.4, 0.5],
             "motion_vector": [0.2, 0.0], "velocity": 0.7}]},
        {"shot_id": "close", "duration_frames": 60, "action_events": [
            {"event_id": "c1", "action_id": "reach", "phase": "movement",
             "frame": 14, "position": [0.41, 0.5],
             "motion_vector": [0.19, 0.0], "velocity": 0.68}]}
    ]
}
report = analyze(project)
candidate = report["transitions"][0]["candidates"][0]
print(candidate["outgoing"], candidate["incoming"])
print(candidate["continuity_score"], candidate["diagnostics"])
```

## Executable JSON example
```json
{
  "project_id": "object-pickup",
  "frame_rate": 24,
  "shots": [
    {"shot_id":"A","duration_frames":72,"action_events":[
      {"event_id":"a1","action_id":"pickup","phase":"movement","frame":30,
       "position":[0.52,0.48],"motion_vector":[0.1,-0.2],"velocity":0.6}]},
    {"shot_id":"B","duration_frames":50,"action_events":[
      {"event_id":"b1","action_id":"pickup","phase":"movement","frame":11,
       "position":[0.53,0.49],"motion_vector":[0.1,-0.19],"velocity":0.58}]}
  ],
  "analysis_options":{"editorial_intent":"seamless_continuity","maximum_candidates":5}
}
```

## Interpretation safeguards
- Scores are heuristic aids, not perceptual truth.
- Missing optional measurements receive a neutral prior; that is not measured agreement.
- Frame offset compares matched shot-local observations; it is not an NLE clip offset.
- Same or immediately following phases may correspond; backward phase jumps are excluded.
- The engine does not decode media, infer pose, identify subjects or measure sound continuity.
- Always review the cut in context.


## Python package installation

The distribution is `cutting-on-action` and the import package is `cutting_on_action`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.
