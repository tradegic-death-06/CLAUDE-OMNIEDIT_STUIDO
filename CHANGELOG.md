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

## 2026-12-04 — Phase 2 Media Understanding (in progress)

- Added the installable `omniedit-media` package with FFprobe stream metadata and FFmpeg scene-change candidate detection.
- Added windowed mono audio RMS/peak, silence, clipping, onset and rough tempo measurements.
- Added optional OpenCV sampled-frame appearance metrics and Farneback optical-flow measurements.
- Added evidence-preserving adapters for Core Editing, Pacing and Rhythm, Match Cut, Smash Cut, Cutting on Action, J-Cut/L-Cut, and Emotional Beat Building.
- Added a versioned evidence-pack JSON Schema, packaged it in the media wheel, and added synthetic FFmpeg media tests plus CI setup for the local FFmpeg toolchain.
- Phase 2 acceptance and CI verification are pending.
