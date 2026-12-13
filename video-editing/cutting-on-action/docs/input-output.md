# Input and Output Reference

A request has `frame_rate` (1 to 240) and at least two ordered shots. Each shot has a `shot_id`, a positive integer `duration_frames`, one or more `action_events` and optionally `shot_size` and `camera_angle_deg`. Event frame indices are zero-based integers inside the shot. `action_id` groups the same action across shots; `subject_id` identifies the performer.

Optional `position` and `motion_vector` are two-number vectors; use normalised image coordinates for position. Optional `velocity` is non-negative; its scale does not matter because velocity is compared as a ratio. Intents: `seamless_continuity`, `accelerated_action`, `dramatic_emphasis`. Unknown keys, booleans, numeric strings and fractional frames are rejected.

The report (`schema_version` 2.0) has, per adjacent pair of shots: `status` (`candidates_found`, `weak_candidates_only` or `no_corresponding_action`), `best_score`, ranked `candidates` and `unpaired_actions`. Each candidate has event references, phases, frame offset, `metrics`, per-component `components`, `continuity_score`, `confidence`, `grade`, `diagnostics` and an `edit` block with the cut-out and cut-in frames. The summary counts recommended, weak-only and no-action transitions. Version 1 counted any transition with a candidate as recommended; version 2 counts only workable or better.
