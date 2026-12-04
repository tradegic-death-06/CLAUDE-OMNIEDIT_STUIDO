# Repository Status

## Phase 0
- [x] Nine existing skills and baseline test suites established.
- [x] MIT licence added.
- [x] Baseline validation and skill tests passed before Phase 1.

## Phase 1 — Shared Foundation
- [x] Initial common Python package and installable project metadata.
- [x] Shared Shot, Transition, Timeline, Finding, and Report models.
- [x] Shared JSON Schemas; the Timeline schema is self-contained and validates without an external registry.
- [x] Schemas included in the built wheel and accessible through package-resource helpers.
- [x] Timeline validation and legacy seconds-field adapter.
- [x] Frame/time conversion utilities.
- [x] JSON/Markdown report rendering and CLI helpers.
- [x] Initial skill scaffold generator.
- [x] Common package installation, compilation, tests, and wheel-resource checks added to CI.
- [x] Root test runner includes common foundation tests.
- [x] Shared report serialization adopted by all remaining skills; four timeline adapters integrated with compatibility tests.
- [x] All nine skills now have Python distribution metadata and documented import-package names.
- [ ] Complete timeline/report deduplication and compatibility wrappers across all nine skills.
- [x] Add machine-readable skill catalog and catalog-aware scaffold/validator.
- [x] Add changed-skill CI discovery, automatic batching below the GitHub matrix limit, and scheduled full validation.
- [x] Add parallel local test execution and scaffold acceptance test.
- [ ] Add repository-level integration and duplicate-implementation regression tests.
- [ ] Validate generated scaffold with repository validator and full test runner.
- [ ] Claude fresh-clone verification of latest branch head.
- [ ] Green GitHub Actions for latest branch head.

Phase 1 is in progress, not complete. Do not begin Phase 2 until all acceptance criteria pass.
