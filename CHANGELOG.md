# Changelog

All notable repository changes are documented here.

## Unreleased — Phase 1 foundation

- Added the installable omniedit-common package with shared Shot, Transition, Timeline, Finding, and Report contracts.
- Added timeline validation, legacy seconds-field adaptation, frame/time conversion, report rendering, and reusable CLI helpers.
- Packaged JSON Schemas inside the Python distribution and exposed resource accessors.
- Made the Timeline schema self-contained with an embedded Shot definition.
- Added common-package tests, wheel-content checks, and CI coverage for the shared foundation.
- Extended the root test runner to include common foundation tests.
- Added shared JSON report serialization to the remaining five skills while preserving skill-specific Markdown reports.
- Added Python distribution metadata and documented import-package names for all nine skills.
- Updated the skill test matrix to install each skill package before testing.

Migration of the nine existing skills and repository-wide integration checks remain in progress.
