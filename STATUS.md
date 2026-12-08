# Repository Status

## Phase 0
- [x] Existing skills and baseline test suites established.
- [x] MIT licence added.
- [x] Baseline validation and skill tests passed before Phase 1.

## Phase 1 — Shared Foundation
- [x] Installable common Python package with shared Shot, Transition, Timeline, Finding, and Report models.
- [x] Shared JSON Schemas packaged in the wheel and accessible through package-resource helpers.
- [x] Timeline validation, legacy adapters, frame/time conversion, report serialization, and CLI helpers.
- [x] Four skill-specific shared Timeline adapters with regression coverage and legacy compatibility preserved.
- [x] Shared CLI argument/output helpers adopted by five analysis CLIs; bespoke subcommand interfaces remain intentionally skill-specific.
- [x] Shared frame/time conversion adopted by J-Cut/L-Cut bridge quantization with legacy ties-to-even rounding preserved.
- [x] Regression coverage for shared CLI defaults, output destinations, missing input, and frame-rounding compatibility.
- [x] all catalogued skills use shared JSON report serialization while retaining domain-specific Markdown output.
- [x] all catalogued skills have Python distribution metadata and documented import-package names.
- [x] Machine-readable skill catalog with catalog-aware scaffold generation and validation.
- [x] Changed-skill CI discovery, bounded batching below GitHub's matrix limit, and scheduled full validation.
- [x] Parallel local test runner and automated `demo-skill` scaffold acceptance check.
- [x] Hash-based regression test against byte-identical report/timeline engine copies.
- [x] Complete repository integration checks, including catalog discovery, package metadata, scaffold creation/removal, and duplicate-engine regression coverage.
- [x] Aggregate parallel test runner exercised for every selected skill batch in CI; common and tooling suites validated separately.
- [x] Fresh GitHub checkout validation and green CI across all catalogued skill suites.
- [x] Phase 1 fast-forward merged to `main`.

## Phase 2 — Media Understanding
- [x] Added the installable `omniedit-media` package with bounded FFprobe metadata inspection.
- [x] Added FFmpeg scene-change candidate detection.
- [x] Added windowed audio RMS/peak, silence, clipping, onset and rough-tempo measurements.
- [x] Added optional OpenCV sampled-frame descriptors and optical-flow motion metrics.
- [x] Added evidence-preserving adapters for seven skill workflows; semantic interpretation remains explicitly unknown.
- [x] Added a versioned JSON evidence schema and package-resource inclusion.
- [x] Added FFmpeg installation, media tests, package import, and wheel-schema checks to GitHub Actions.
- [x] Included media tests in the aggregate test runner.
- [x] Synthetic FFmpeg media tests, shared foundation tests, repository tooling checks, and all catalogued skill suites passed in GitHub Actions (PR validation run #102).
- [x] Hardened source preservation, finite-value validation, audio RMS calculation, onset counting, and shared Timeline adapter compatibility.
- [x] Verified media package installation, imports, wheel build, and bundled evidence schema.
- [x] Documented the evidence-pack CLI, optional vision dependencies, and semantic limitations.

## Phase 3 — Creative Brain and EDL (complete)
- [x] Defined the boundary between measured media evidence, model-led editorial reasoning, and future execution.
- [x] Added installable `omniedit-brain` package and versioned EDL 1.0 JSON Schema.
- [x] Added source-referenced video, audio, still and graphic clip decisions with independent track timing, editorial rationale and evidence references.
- [x] Added optional audio-to-picture provenance links so J-cut/L-cut timing can be represented without conflating picture and sound edits.
- [x] Added deterministic validation for IDs, source references, source bounds, timing, same-track overlap and declared duration.
- [x] Added EDL summary and validation CLI; no rendering or source modification.
- [x] Added synthetic EDL acceptance tests and package wheel/schema checks to CI.
- [x] Added bounded BM25 skill retrieval from the machine-readable catalog; returns a top-k shortlist and section metadata rather than loading the whole library.
- [x] Added retrieval CLI, path-traversal protection, and ranking/CLI acceptance tests.
- [x] Added an explicit editorial-plan contract and deterministic plan-to-EDL compiler; it preserves supplied choices/provenance and never selects footage or infers timing.
- [x] Added `omniedit-plan` CLI, documentary plan example, compiler/CLI acceptance tests, and CI smoke validation.
- [x] Reviewed the EDL contract against the existing editing skills and Phase 2 evidence-pack boundaries.
- [x] GitHub Actions run #140 passed: package installs/imports, common/media/brain tests, all catalogued skill suites, schema validation, wheel builds and bundled schema checks.
- [x] Fixed the EDL example/test formatting issue found by the first CI run and reran the complete workflow successfully.
- [x] Final GitHub Actions run #178 passed: package installation/imports, retrieval CLI, plan-to-EDL compile and validation, wheel/schema packaging, common/media/brain tests, repository tooling, and all catalogued skill suites.
- [x] Phase 3 pull request #2 reviewed, marked ready, and squash-merged to `main` as `4b13e06ed4d66fbae7399ec526554149f97f2c64`.

**Phases 1, 2, and 3 are complete and merged to `main`. Phase 4 capabilities are present in the repository as described below.**

## Phase 4 — Rendering, verification and repository operations
- [x] Added the render core that compiles supported EDL 1.1 operations to FFmpeg and rejects unsupported operations.
- [x] Added render verification, evidence reports and frame contact sheets.
- [x] Added output splitting and proxy generation commands.
- [x] Added cut-side audio and optional face-position measurement through the `measure-cuts` command.
- [x] Added data-only community contribution rules and validation.
- [x] Added safety, usage-limit and security documentation, including the owner-operated CI render-worker boundary.
- [x] Added CI checks for repository validation, package tests, render capability-matrix consistency, community data validation and workflow hardening.
