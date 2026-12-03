# Input and Output Reference

A project has a frame_rate (1–240) and at least two ordered shots. Each shot has a shot_id, positive duration_frames and one or more action_events. Event frame indices are zero-based and must fall within the shot. action_id groups the same semantic action across shots; subject_id identifies the performer or actor consistently.

Optional position and motion_vector are two-number vectors. Use normalized image coordinates for position and consistent vector units across shots. Optional velocity must be non-negative and consistently scaled. Supported intents are seamless_continuity, accelerated_action and dramatic_emphasis.

The report includes candidate event references, shot-local frames, action phases, frame offset, component metrics, continuity score and diagnostics. A transition with no matching action is marked no_corresponding_action.
