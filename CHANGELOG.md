# Changelog

All notable repository changes are documented here.

## 2026-12-04 — Phase 1 Shared Foundation

- Added the installable omniedit-common package with shared Shot, Transition, Timeline, Finding, and Report contracts.
- Added timeline validation, legacy seconds-field adaptation, frame/time conversion, report rendering, and reusable CLI helpers.
- Packaged JSON Schemas inside the Python distribution and exposed resource accessors.
- Made the Timeline schema self-contained with an embedded Shot definition.
- Added common-package tests, wheel-content checks, and CI coverage for the shared foundation.
- Extended the root test runner to include common foundation tests.
- Centralized JSON report serialization across all nine skills while preserving skill-specific Markdown reports.
- Added a hash-based regression test that rejects byte-identical report/timeline engine copies.
- Added Python distribution metadata and documented import-package names for all nine skills.
- Added a machine-readable skill catalog and made the skill scaffold update it automatically.
- Added changed-skill CI discovery, bounded matrix batching, scheduled full runs, and parallel local test execution.
- Added an automated scaffold acceptance check that validates and removes its temporary `demo-skill`.
- Routed each CI skill batch through the aggregate parallel test runner, while keeping common/tooling validation separate.
- Updated repository indexes to use the machine-readable catalog.

Phase 1 implementation and CI acceptance completed; fast-forward merged to `main`.

- Adopted shared CLI argument, JSON input, and output helpers in Cutting on Action without changing its existing command-line interface.
- Replaced J-Cut/L-Cut bridge frame quantization arithmetic with the common rational frame/time conversion API.
- Added regression coverage for shared CLI helper defaults, file output, stdout output, and missing-input errors.

- Completed Phase 1 CLI/timebase integration hardening and preserved legacy frame-rounding behaviour.
- Final GitHub Actions acceptance: shared package/tooling validation and all nine skill test suites passed on commit `28650c9`.


## 2026-12-04 — Phase 2 Media Understanding (complete)

- Added the installable `omniedit-media` package with FFprobe metadata, FFmpeg scene candidates, audio signal measurements, and optional OpenCV visual/motion metrics.
- Added evidence-preserving adapters for seven existing skill workflows and a versioned, wheel-packaged evidence schema.
- Rebased Phase 2 implementation onto a clean branch from the latest Phase 1 `main` foundation rather than merging the diverged prototype branch.
- Added FFmpeg-backed synthetic media tests, package/wheel checks, and media-suite integration into GitHub Actions and the aggregate test runner.
- Hardened source-preservation checks, input validation, weighted audio RMS, and onset peak counting.
- Verified generated scene timelines against the shared Phase 1 Timeline model.
- GitHub Actions acceptance passed: media tests, common tests, repository tooling, and all nine skill suites (PR validation run #102).
