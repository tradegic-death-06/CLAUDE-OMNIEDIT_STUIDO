# Analysis Methodology

## Correspondence
Events are paired only when `action_id` and `subject_id` both match. Adjacent shots are evaluated in sequence; non-adjacent matching is outside scope. Actions seen on only one side are listed as `unpaired_actions`, with the reason `subject_mismatch` when the same action appears with a different subject.

## Phase gate
Phases are ordered preparation, initiation, movement, contact, follow-through, recovery, completion. Same-phase pairs score 1.0. The next phase scores 0.65 (0.9 for `accelerated_action`). The previous phase scores 0.35 and is warned about because the action repeats. Gaps of two phases or more are not candidates.

## Score
Weighted mean of the components that have data: direction 0.22, phase 0.20, cut point 0.15, velocity 0.13, position 0.12, framing 0.10, room 0.08. Missing components are left out and reported through `confidence`; they are never scored as agreement. This replaces the neutral prior of 0.7 used in version 1.

- Direction is the angle between motion vectors (20 degrees free, 90 degrees full), independent of vector length.
- Velocity is the relative difference (15 percent free, 60 percent full), independent of units.
- Position is the distance in normalised image units (0 at 0.35).
- Room is the picture before the cut frame in the outgoing shot and after the cut frame in the incoming shot, against 0.5 s.
- Cut point rates the two phases as places to cut; stillness halves it.
- Framing applies the 30 degree rule to shots of the same subject.

Candidate ordering is stable: score descending, then outgoing frame, then incoming frame. Grades are strong (80 or more), workable (60 to 80) and weak.

## Offset semantics
`incoming_frame_offset` = incoming.frame - outgoing.frame. It compares shot-local coordinates; it is not an NLE clip offset and does not account for timecode, handles, retiming or variable frame rate. `edit.cut_out` and `edit.cut_in` give the shot-local frames to cut at.
