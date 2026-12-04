# OMNIEDIT Creative Brain — Phase 3

The Creative Brain defines the boundary between editorial reasoning and executable operations. Phase 3 introduces a versioned, machine-readable Editorial Decision List (EDL) and deterministic validation.

## Architecture

1. **Media evidence (Phase 2):** FFprobe/FFmpeg/OpenCV measurements and supplied annotations. Measurements are not semantic understanding.
2. **Creative reasoning (model/skill layer):** interpret the brief and available evidence; identify narrative purpose, compare editorial alternatives, and state decisions, rationale, assumptions, and unresolved questions.
3. **EDL contract (this package):** represent source-referenced editorial decisions and validate timing, source references, track overlaps, and declared duration.
4. **Execution (Phase 4):** a future renderer may consume a validated EDL. It is not implemented here.

The EDL validator does not decide what makes a good edit. It checks whether explicit decisions are structurally coherent and traceable. Unknown facts remain unknown; evidence references are provenance labels and are not independently verified.

## Install

From the repository root:

```bash
python -m pip install -e './brain[test]'
```

Python 3.10+ is required.

## Validate an EDL

```bash
omniedit-edl examples/documentary-assembly.edl.json
omniedit-edl examples/documentary-assembly.edl.json --output validation-report.json
```

Exit codes: 0 valid, 1 structurally invalid, 2 input/output error.

## EDL 1.0 contract

- Sources use stable IDs and URIs. Optional duration bounds enable source-range checks.
- Clips refer to source IDs and use source-relative in/out seconds plus timeline-relative start seconds.
- Tracks are explicit; clips may overlap across tracks, but same-track overlaps are rejected in 1.0.
- Evidence references, editorial intent, rationale, role, assumptions, and unresolved questions preserve decision provenance.
- Frame rate and total timeline duration are optional but validated when supplied.
- Unknown extension fields are preserved for forward-compatible metadata.

See `src/omniedit_brain/schemas/edl.schema.json` for the JSON Schema.

## Example

```json
{
  "schema_version": "1.0",
  "project": {
    "title": "Documentary assembly",
    "brief": "Introduce the location, then establish the central question",
    "format": "documentary"
  },
  "frame_rate": 25,
  "sources": [
    {"id": "A001", "uri": "media/location.mp4", "duration_seconds": 42},
    {"id": "A002", "uri": "media/interview.mp4", "duration_seconds": 360}
  ],
  "clips": [
    {
      "id": "C001",
      "source_id": "A001",
      "source_in_seconds": 3.2,
      "source_out_seconds": 8.4,
      "timeline_start_seconds": 0,
      "track": "V1",
      "role": "establishing",
      "editorial_intent": "Orient the audience before introducing testimony",
      "rationale": "The brief prioritises geographic context",
      "evidence_refs": ["scene:0001"]
    },
    {
      "id": "C002",
      "source_id": "A002",
      "source_in_seconds": 51,
      "source_out_seconds": 64.5,
      "timeline_start_seconds": 5.2,
      "track": "V1",
      "role": "interview",
      "editorial_intent": "State the central question",
      "rationale": "Transcript annotation marks this as the first complete statement",
      "evidence_refs": ["transcript:line-008"]
    }
  ],
  "decisions": [],
  "assumptions": [],
  "unresolved_questions": [],
  "provenance": {"evidence_pack": "evidence.json"}
}
```

## Scope boundary

EDL 1.0 describes source-referenced clips and track placement, including separate audio-picture timing. It does not encode transition curves, effects, retiming, compositing, mix automation, NLE project generation, rendering, export, or automatic media modification. Do not treat a valid EDL as a rendered or playback-verified edit.
