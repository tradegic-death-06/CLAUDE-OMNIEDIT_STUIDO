# OMNIEDIT Creative Brain

The Creative Brain defines the boundary between editorial reasoning and executable operations. It provides bounded skill retrieval, a versioned Editorial Decision List (EDL), and deterministic validation.

## Architecture

1. **Media evidence (Phase 2):** FFprobe/FFmpeg/OpenCV measurements and supplied annotations. Measurements are not semantic understanding.
2. **Creative reasoning (model/skill layer):** interpret the brief and available evidence; identify narrative purpose, compare editorial alternatives, and state decisions, rationale, assumptions, and unresolved questions.
3. **Skill retrieval (this package):** rank catalogued skills for a task using bounded BM25 lexical retrieval; return a shortlist and section headings rather than loading the whole library into model context.
4. **EDL contract (this package):** represent source-referenced editorial decisions and validate timing, source references, track overlaps, and declared duration.
5. **Rendering:** a validated EDL can be compiled to video by the [omniedit-render package](../render/README.md).

Neither retrieval nor EDL validation makes creative decisions. Retrieval supplies candidate knowledge; the reasoning layer must decide which techniques fit the brief and evidence. The plan compiler converts those explicit decisions into a validated EDL without automatic shot selection or timing inference. The EDL validator checks structure rather than judging artistic quality.

## Install

From the repository root:

```bash
python -m pip install -e './brain[test]'
```

Python 3.11 or newer is recommended for the whole toolchain; omniedit-brain itself declares >=3.10.

## Retrieve relevant skills

```bash
omniedit-skills "J-cut L-cut incoming dialogue prelap" --root . --top-k 5
omniedit-skills "narrative structure documentary evidence" --root . --top-k 3 --output skill-shortlist.json
```

The retrieval engine reads the machine-readable `skill-catalog.json`, extracts skill names, descriptions and section headings, then applies BM25 ranking through a persistent inverted index. The first query after a catalog change rebuilds the local retrieval-index cache file; warm queries reuse the in-process postings and do not rescan or retokenize skill files. Update `skill-catalog.json` whenever searchable skill content changes. Use `search_skills(..., rebuild_index=True)` to force a rebuild. It returns only the top matches, matched terms and compact section metadata. It does not load the full library into the model context, infer semantic truth, or automatically apply a technique. It is lexical retrieval, not an embedding model; ambiguous tasks require broader queries and human/model judgement.

## Compile an editorial plan into an EDL

The reasoning layer (or a human editor) authors an explicit plan using source IDs, source in/out points, timeline positions, tracks, editorial intent, rationale, and evidence references. The compiler does not choose shots, infer timings, or invent story facts; it copies only the declared EDL fields and runs the same deterministic validator.

```bash
omniedit-plan brain/examples/documentary-plan.json --output assembly.edl.json
omniedit-edl assembly.edl.json
```

The plan may carry provenance for the media evidence pack and retrieved skill shortlist, plus assumptions and unresolved questions. Those fields remain attached to the EDL for review. A successful compile means the plan satisfies the EDL 1.0 or 1.1 structural contract, not that its creative decisions are correct.

## Validate an EDL

```bash
omniedit-edl brain/examples/documentary-assembly.edl.json
omniedit-edl brain/examples/documentary-assembly.edl.json --output validation-report.json
```

Exit codes: 0 valid, 1 structurally invalid, 2 input/output error.

## EDL 1.0 and 1.1 contracts

**EDL 1.0** defines source-referenced clips, track placement, timing, and editorial provenance. **EDL 1.1** retains that base contract and adds explicit operations:

- Transitions: `dissolve`, `crossfade`, `fade`, `wipe`, `dip_to_black`, `dip_to_white`, and `match_cut`.
- Speed: a positive constant speed factor or a ramp with ordered `time_seconds`/`speed` keyframes.
- Framing/transform: normalized `crop` rectangle, `zoom`, `position` (`x`/`y`), `rotation_degrees`, and transform keyframes carrying those values.
- Audio operations: `gain_db`, `fade_in_seconds`, `fade_out_seconds`, `replace_source_id`, and `replace_source_in_seconds`.
- Rectangular `regions` with operation `inpaint` or `delogo`, normalized `x`/`y`/`width`/`height`, and optional start/end times.
- Text on title-kind clips (`text.content` and explicit `text.font_file`) and separate `title_clips` with text, timing, and style/font-file fields.

Both versions use stable source IDs and URIs, source-relative in/out points, timeline-relative starts, tracks, and evidence/editorial provenance. Optional source duration, frame rate, and timeline duration are validated when supplied. Audio clips can carry picture-source provenance for J-cut/L-cut timing. The validator preserves unknown extension fields for forward-compatible metadata.

See `src/omniedit_brain/schemas/edl.schema.json` for the JSON Schema.

## Example

```json
{
  "schema_version": "1.0",
  "project": {
    "title": "Documentary assembly",
    "brief": "Establish the location, then introduce the central question",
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
  "unresolved_questions": []
}
```

## Scope boundary

EDL 1.0 describes source-referenced clips, tracks, timing, and provenance only. EDL 1.1 adds transitions, speed changes and ramps, framing operations (crop, zoom, position, rotation and keyframes), audio gain/fades/replacement, rectangular delogo/inpaint regions, and text/title clips. The renderer supports only the operations listed as supported in the [render capability matrix](../render/README.md); a valid EDL is not itself a rendered or playback-verified edit.
