---
name: short-concrete
description: Detect short jump-cut candidates from annotated source intervals and report measurable gaps for editor review before timeline assembly.
---

# Short Concrete Skill

## Purpose

This package identifies candidate jump cuts between adjacent annotated intervals from the same source. It compares the outgoing and incoming source positions at 24 fps and reports only measurable discontinuities. It does not decide whether an abrupt transition is artistically appropriate; the editor makes that decision using the surrounding scene and performance.

## Workflow

Load the source interval records and sort them by timeline position. Compare each outgoing source_out value with the next source_in value after converting both to frame positions. The configured max_gap_frames threshold is 2 frames. Record the measured gap, source identifiers, and candidate classification so the editor can inspect the exact boundary.

## Input contract

The JSON input requires source_id, source_in, source_out, frame_rate, and max_gap_frames. The source_in and source_out values must be finite non-negative seconds, and frame_rate must be positive. Reject if an interval ends before it starts or if either source identifier is missing. Unknown annotations remain unknown rather than receiving invented defaults.

## Executable implementation

Call analyze_jump_cut(payload) from the jump_cut package to validate and compare adjacent intervals. MAX_GAP_FRAMES defines the default candidate threshold, while the payload may provide an explicit validated override. The function returns structured records with source_id, gap_frames, and a reason code. It never changes media or writes an edit decision list.

## Editorial review and safeguards

Inspect the candidate in its full scene context and listen for dialogue or ambience discontinuities before accepting it. Reject if the proposed boundary crosses a required continuous action or contradicts the supplied source annotations. The analysis fails when timing values are invalid or identifiers cannot be resolved. A candidate is not an instruction to cut.

## Limitations

This package does not infer actor intent, facial expression, narrative meaning, or emotional effect from pixels. It uses only supplied interval metadata and deterministic frame arithmetic. Review the full sequence at normal speed before editing, and preserve the original source media and annotations for audit.
