# Editorial methodology

## A-roll, B-roll and cutaways

A-roll is the primary narrative or performance track. B-roll is supporting footage that contributes context, illustration, detail, action, atmosphere or other visual information. A cutaway temporarily redirects the picture away from the primary subject/action; it can be B-roll, but the terms are not interchangeable.

## Scoring model

Each asset/segment pair receives seven normalized metadata scores: narrative relevance (25%), editorial-purpose match (20%), visual continuity (15%), information value (15%), shot diversity (10%), duration suitability (10%) and technical usability (5%). Profile JSON files may adjust these weights, but weights must total 1.0. The resulting score is a ranking heuristic, not a quality guarantee.

## Selection and placement

Candidates are ranked per A-roll segment. A profile controls the minimum candidate score, coverage threshold and maximum candidate count. Proposed placement uses the first supplied edit point or the segment midpoint as an anchor. Placement is clamped to the A-roll segment and source duration. These values are timeline-second suggestions, not frame-accurate NLE instructions.

## Integrity

A `verified_context` flag is supplied by the operator. The engine does not independently verify it. Illustrative footage, reconstructions and unverified contextual footage generate warnings so an editor can avoid presenting generic imagery as direct evidence.

## Limitations

The engine reads structured metadata only. It does not decode video, inspect pixels, perform speech recognition, detect objects, track subjects, measure motion, compare frames or verify claims. Duplicate detection compares descriptive metadata fingerprints, not the underlying media files.

Profile JSON files are the editable repository configuration. Equivalent built-in profile defaults are embedded in the package so installed wheels retain profile-specific behavior when the repository-level `profiles/` directory is not present.
