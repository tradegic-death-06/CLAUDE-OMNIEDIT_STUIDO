# Input and output contract

The canonical input is demonstrated in `examples/coffee_production.json` and formally described by `schemas/project.schema.json`.

Each A-roll segment requires a unique `segment_id`, `start` and `end` in project-timeline seconds. Optional fields include `topic`, `visual_need`, `need_type`, `subjects`, `location`, `edit_points`, `time_of_day`, `screen_direction`, `continuity_group` and `claim_type`.

Each B-roll asset requires a unique `asset_id`, human-readable `description` and positive source `duration`. Optional metadata includes subjects, actions, topics, tags, purpose labels, location, shot type, technical quality, verified-context flag, illustrative-only flag and reconstruction flag.

The report contains ranked recommendations, score breakdowns, suggested placement windows, coverage gaps, edit-point coverage, potential metadata duplicates, unused assets, warnings and methodology/limitations. `schemas/report.schema.json` describes the stable report envelope.
