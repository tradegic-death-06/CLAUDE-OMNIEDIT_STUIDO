---
name: cutting-on-action
version: 2.0.0
description: Analyze metadata-annotated action events across adjacent shots and rank candidate cut points for movement continuity. Scores phase, position, screen direction, speed, picture room, cut phase and framing change, and writes the exact cut-out and cut-in frames.
---

# Cutting on Action

<!-- import_package: cutting_on_action -->

## Purpose

Cutting on action hides an edit inside a movement: the shot changes while a hand reaches, a door swings or a fist lands, so the viewer follows the motion and does not notice the cut. It works only when both shots show the same instant of the same action in the same direction at about the same speed. This skill takes frame-level observations of the action in each shot, pairs the observations that describe the same action and subject, scores every possible cut, and states the frame to leave the first shot and the frame to enter the second.

It analyses supplied annotations; it does not decode video, track subjects or measure sound. It does not choose which shots to use (use story structure), judge continuity of props or wardrobe (use the continuity skill) or decide whether a cut is a jump (use the jump cut skill, which the framing check borrows from).

## Editorial workflow

1. Log the action in each shot at the frames where it is visible: its `phase` (`preparation`, `initiation`, `movement`, `contact`, `follow_through`, `recovery`, `completion`), `frame` (zero-based), and, where measured, `position` (normalised 0 to 1), `motion_vector` and `velocity`.
2. Give both shots the same `action_id` and `subject_id` for the same action by the same performer; shots are only paired on that match.
3. Add `shot_size` and `camera_angle_deg` per shot so the framing change can be checked.
4. Choose the intent: `seamless_continuity` (invisible cut), `accelerated_action` (the cut skips ahead to compress time) or `dramatic_emphasis` (the cut lands on impact).
5. Run the analysis and read the components of the top candidate, not only the score.
6. Set the cut in the editor at the frames in `edit`, then play it at full speed with sound before accepting it. Check the performance, eyeline and sound that the score cannot see.
7. Record why you accepted or overrode the top candidate.

## Input contract

A JSON object with `project_id`, `frame_rate` (1 to 240, default 25), at least two `shots` (at most 500) in order, and optional `analysis_options` (`editorial_intent`, `maximum_candidates` 1 to 100, `min_room_s` 0 to 10).

Each shot needs a unique `shot_id`, an integer `duration_frames` of 1 or more and 1 to 200 `action_events`; `shot_size` (seven sizes from `extreme_wide` to `extreme_close`) and `camera_angle_deg` (0 to 360) are optional. Each event needs a unique `event_id`, a `phase` and an integer `frame` inside the shot; `action_id` (defaults to the event id), `subject_id` (default `subject_1`), `position` (two numbers), `motion_vector` (two numbers) and `velocity` (0 or more) are optional.

Unknown keys, booleans or text where numbers belong, fractional frame numbers and frames outside the shot are rejected with an error naming the field. Missing optional measurements are never counted as agreement: that component is left out of the score and lowers confidence.

## Executable implementation

The standard-library package `cutting_on_action` (Python 3.10+) runs from `video-editing/cutting-on-action`:

```bash
python -m cutting_on_action.cli examples/matched_action.json --format markdown
python -c "import json; from cutting_on_action import analyze; print(analyze(json.load(open('examples/matched_action.json')))['summary'])"
```

The CLI exits 0 on success and 2 on invalid input. The report lists, per adjacent pair of shots, the ranked candidates, a `status`, the best score and any actions seen on only one side.

### Scoring and confidence

The continuity score is the weighted mean, 0 to 100, of the components that have data: `direction` 0.22, `phase` 0.20, `cut_point` 0.15, `velocity` 0.13, `position` 0.12, `framing` 0.10 and `room` 0.08. Grades: 80 or more `strong`, 60 to 80 `workable`, below 60 `weak`. A transition is `candidates_found` when its best candidate is workable or better, `weak_candidates_only` when it is not, and `no_corresponding_action` when no pair is eligible.

- `phase`: the same phase scores 1.0; the next phase 0.65 (0.9 for `accelerated_action`); the previous phase 0.35, because the action repeats; a gap of two phases or more is not a candidate.
- `direction`: the angle between the two motion vectors. 20 degrees or less is 1.0, 90 degrees or more is 0, linear between. A reversal of 90 degrees or more is reported as a screen-direction reversal. A subject moving in one shot and still in the other scores 0; both still leaves the component out. Vector length does not matter.
- `position`: distance between the two positions, 0 at 0.35 of the frame.
- `velocity`: the relative difference, free to 15 percent and full at 60 percent, so the units do not matter.
- `room`: the shorter of the seconds of picture before the cut frame in the first shot and after the cut frame in the second, against 0.5 s (0.25 s for `accelerated_action`, 0.75 s for `dramatic_emphasis`).
- `cut_point`: how well the two phases suit a cut. `movement` is 1.0 and `completion` 0.1 for `seamless_continuity`; `dramatic_emphasis` makes `contact` 1.0. Two nearly still shots (velocity under 0.05) halve it.
- `framing`: the 30 degree rule for two shots of the same subject: the shortfall from 30 degrees at the same size, halved at one size step and zero from two steps. A cut on action between two nearly identical frames still reads as a jump.
- `confidence` is the share of the weight that had data, so a candidate with no measurements shows it.

Each candidate carries `edit.cut_out` and `edit.cut_in`, the shot-local frames that show the same instant. `incoming_frame_offset` is the incoming frame minus the outgoing frame; it is not a clip slip.

## Editorial review and safeguards

- A high score means the annotations agree, not that the cut works. If the annotation is wrong, the score is confidently wrong.
- A screen-direction reversal is the most damaging mismatch. Check `axis_side` in the continuity or multicam skill before overriding it; mirroring a shot flips text and logos.
- Cut a few frames into the incoming action rather than on its first frame: the viewer needs two or three frames to find the new angle, so judge the candidate at speed.
- A strong score on `phase` and `position` with a `weak` `framing` is a jump cut with good timing; change the angle or size.
- `accelerated_action` accepts the next phase on purpose; do not use it for a seamless match of a single moment.
- Variable frame rate, retimed clips and handles are outside the data; offsets are shot-local.

## Limitations

The skill cannot see the footage or hear the sound. Position, motion and velocity are only as good as the annotator's measurement, and its numeric limits (20 and 90 degrees, 15 and 60 percent, 0.35 of frame, 0.5 s of room, the weights) are practitioner heuristics, not standards. Review every candidate in the editor.

## Python package installation

The distribution is `cutting-on-action` and the import package is `cutting_on_action`. From this skill directory, install it with `python -m pip install -e .`; it has no runtime dependencies. Run the tests with `python -m pytest tests -q`.
