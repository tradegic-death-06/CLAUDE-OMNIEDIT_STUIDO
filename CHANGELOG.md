# Changelog

All notable repository changes are documented here.

## Unreleased — Phase 1 foundation

- Added the installable omniedit-common package with shared Shot, Transition, Timeline, Finding, and Report contracts.
- Added timeline validation, legacy seconds-field adaptation, frame/time conversion, report rendering, and reusable CLI helpers.
- Packaged JSON Schemas inside the Python distribution and exposed resource accessors.
- Made the Timeline schema self-contained with an embedded Shot definition.
- Added common-package tests, wheel-content checks, and CI coverage for the shared foundation.
- Extended the root test runner to include common foundation tests.
- Centralized JSON report serialization across all nine skills while preserving skill-specific Markdown reports.
- Added a hash-based regression test that rejects byte-identical report/timeline engine copies.
- Added Python distribution metadata and documented import-package names for all nine skills.
- Updated the skill test matrix to install each skill package before testing.

- Added a machine-readable skill catalog and made the skill scaffold update it automatically.
- Added changed-skill CI discovery, bounded matrix batching, scheduled full runs, and parallel local test execution.
- Added an automated scaffold acceptance check that validates and removes its temporary skill.

- Updated both repository indexes to point to the machine-readable catalog.
- Routed each CI skill batch through the aggregate parallel test runner, while keeping common/tooling validation separate.

Phase 1 implementation and CI acceptance are complete; merge to main remains pending.
