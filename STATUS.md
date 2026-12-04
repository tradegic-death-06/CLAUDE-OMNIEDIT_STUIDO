# Repository Status

## Phase 0
- [x] Nine existing skills and baseline test suites established.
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
- [x] All nine skills use shared JSON report serialization while retaining domain-specific Markdown output.
- [x] All nine skills have Python distribution metadata and documented import-package names.
- [x] Machine-readable skill catalog with catalog-aware scaffold generation and validation.
- [x] Changed-skill CI discovery, bounded batching below GitHub's matrix limit, and scheduled full validation.
- [x] Parallel local test runner and automated `demo-skill` scaffold acceptance check.
- [x] Hash-based regression test against byte-identical report/timeline engine copies.
- [x] Complete repository integration checks, including catalog discovery, package metadata, scaffold creation/removal, and duplicate-engine regression coverage.
- [x] Aggregate parallel test runner exercised for every selected skill batch in CI; common and tooling suites validated separately.
- [x] Fresh GitHub checkout validation and green CI across all nine skill suites.
- [x] Phase 1 fast-forward merged to `main`.

## Phase 2 — Media Understanding

- [x] Added the installable `omniedit-media` package with bounded FFprobe metadata inspection.
- [x] Added FFmpeg scene-change candidate detection.
- [x] Added windowed audio RMS/peak, silence, clipping, onset and rough-tempo measurements.
- [x] Added optional OpenCV sampled-frame descriptors and optical-flow motion metrics.
- [x] Added evidence-preserving adapters for seven skill workflows; semantic interpretation remains explicitly unknown.
- [x] Added a versioned JSON evidence schema and package-resource inclusion.
- [x] Rebased implementation work onto a clean branch from the current Phase 1 `main` foundation.
- [x] Added FFmpeg installation, media tests, package import, and wheel-schema checks to GitHub Actions.
- [x] Included media tests in the aggregate test runner.
- [x] Synthetic FFmpeg media tests, shared foundation tests, repository tooling checks, and all nine skill suites passed in GitHub Actions (PR validation run #92).
- [x] Hardened source preservation, finite-value validation, audio RMS calculation, onset counting, and shared Timeline adapter compatibility.
- [x] Verified media package installation, imports, wheel build, and bundled evidence schema.
- [x] Documented the evidence-pack CLI, optional vision dependencies, and semantic limitations.

**Phase 1 is complete and merged to `main`. Phase 2 implementation and acceptance are complete on `phase2-media-foundation`; Phase 3 rendering has not started.**
