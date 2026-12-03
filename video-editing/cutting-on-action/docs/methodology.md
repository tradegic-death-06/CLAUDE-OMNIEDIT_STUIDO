# Analysis Methodology

## Correspondence
Events are paired only when action_id and subject_id match. Adjacent shots are evaluated in sequence; non-adjacent matching is outside scope.

## Phase gate
Phases are ordered preparation, initiation, movement, contact, follow-through, recovery, completion. Same-phase pairs are fully eligible. A pair advancing exactly one phase is eligible with a penalty. Backward or larger phase jumps are rejected.

## Score
The deterministic weighted score uses phase 35%, position 25%, motion vector 25%, velocity 15%. Distances are linearly normalized using scales 0.35, 0.5 and 1.0 respectively. Missing optional modalities receive a neutral prior of 0.7 and must not be interpreted as measured agreement.

Editorial intent can add a small ranking adjustment for accelerated action or dramatic emphasis. Candidate ordering is stable: score descending, then outgoing frame, then incoming frame.

## Offset semantics
incoming_frame_offset = incoming.frame - outgoing.frame. It compares shot-local coordinates; it is not an NLE clip offset and does not account for timecode, handles, retiming or variable frame rate.
