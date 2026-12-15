# Changelog

All notable repository changes are documented here.

## 2026-12-15 — Smash Cut 2.0

- Rebuild `video-editing/smash-cut` (skill 7): missing annotations are now left out of the score and lower confidence (they were scored as zero contrast, so sparse data under-reported); tonal, visual, emotional and narrative contrast are graded (word overlap, shot-scale steps, valence and arousal distance) instead of string inequality, so calm to chaotic outscores calm to serious; the recommendation follows the profile threshold (it used fixed 75/55/35 cut-offs, so comedy and drama disagreed with their own verdicts); positive timing offsets are no longer silently dropped and are flagged `needs_handle`, times snap to `frame_rate`; gaps between shots are reported; `audio_motif` and `rhythm_pattern` are scored; unknown shot fields are rejected and all shot errors are reported together; treatments, new diagnostics (`DIFFUSE_CONTRAST`, `LOUDNESS_SHOCK`, `SHORT_SETUP`, `SHORT_PAYOFF`, `GAP_BETWEEN_SHOTS` and others) and sequence findings for overuse, clustering and repeated drivers; `--fail-on`; built-in profiles are embedded so the CLI works from any directory. Removes about a dozen duplicate engine modules that had drifted from the main engine, fixes the strict shot schema and the misspelled schema id, adds references, STATUS and 92 tests (46 before). Breaking: report `schema_version` is "2.0" and the report shape changed.

## 2026-12-14 — Core Editing 2.0

- Rebuild `video-editing/core-editing` (skill 1): strict profile validation (typos like `expected_widht` and bool or string numbers are rejected instead of ignored or crashing); unparsable durations are reported instead of silently skipped; new checks for variable frame rate, interlacing, display rotation, pixel aspect, odd dimensions, codec, pixel format, colour tags, audio presence and sample rate; cross-file checks for mixed frame rates, sample rates, resolutions and possible duplicates; image-sequence gap and empty-frame detection; hidden files such as `._clip.mov` and symlinks no longer probed or followed by default; audit adds duplicate names, case collisions, unsafe names and over-long paths; `--fail-on`, `--preset`, `--jobs`, reproducible timestamps via `SOURCE_DATE_EPOCH`; `report` honours `--no-probe`. Adds a real report schema and 60 tests (7 before), including ffmpeg end-to-end tests.

## 2026-12-14 — Cutaways and B-Roll 2.0

- Rebuild `video-editing/cutaways-and-b-roll` (skill 9): inserts are planned as windows that straddle edit points with a lead and tail, instead of one box at the first edit point; the profile hold range is honoured (the old duration code reduced to `min(high, source)` and ignored the low bound); missing continuity or provenance data lowers confidence instead of scoring as agreement; an integrity gate blocks allegations without verified actual or archive footage, restricted rights and watermarks; strict validation (unknown fields, booleans, numeric strings, overlapping A-roll); variety evaluated in timeline order; stemmed relevance with synonyms; findings with severities and `--fail-on`; treatments and confidence. Breaking changes to `claim_type`, footage flags, `--profiles` and the report shape. Adds references and 81 tests.

## 2026-12-14 — Match Cut 2.0

- Rebuild `video-editing/match-cut` (skill 5): strict validation that reports every error at once and no longer crashes on non-numeric `composition`; direction by vector angle (a 90 degree turn is no longer half a match); tighter centre matching; symmetric CIELAB palette distance (the old one-way RGB check scored a palette that contained a red as identical to red-green-blue); the `framing` label is now used; per-profile critical dimensions so an average cannot hide a failed one; verdicts, match kind and concrete reframe, grade, flip and phase adjustments; documented diagnostics `EYELINE_TARGET_CHANGE` and `SUBJECT_ID_CHANGE` are now actually emitted; `--settings` optional; `--fail-on`. Adds a sequence schema and 93 tests.

## 2026-12-13 — Cutting on Action 2.0

- Rebuild `video-editing/cutting-on-action` (skill 8): strict input validation; seven scored components (phase, position, screen direction by vector angle, relative velocity, picture room, cut phase, framing change); missing data lowers confidence instead of scoring a neutral 0.7; grades, exact cut-out and cut-in frames, and unpaired-action reporting. Fix the input JSON Schema, which nested `analysis_options` inside `shots` and could not resolve its `$ref`. The recommended-cut count now counts only workable or better transitions. Adds references and 37 tests.

## 2026-12-13 — Multicam Editing skill

- Add `video-editing/multicam-editing` (skill 12): scores every angle switch in a multicamera programme for sync error and drift, wrong-speaker coverage, 30 and 180 degree breaches, eyeline, hold, camera colour and audio matching and missing footage; prescribes numbered fixes with scored replacement angles; flags late speaker changes, ping-pong cutting, drift, angle overuse and long stretches without a wide. Annotations in, report out; it does not read footage.

## 2026-12-10 — Community trust model

- Document in `docs/COMMUNITY_CONTRIBUTIONS.md` that no tool reads `community/` today, that validator success is not approval, how provenance is reviewed, and how community data must be treated if a tool ever consumes it.

## 2026-12-10 — Docs checks cover docs/

- The documentation consistency test now also checks the four files in `docs/` (links, commands, skill counts, Python versions) and fails if a new `docs/*.md` is not listed.

## 2026-12-10 — EDL speed overlap fix

- Fix: the EDL 1.1 validator ignored clip `speed` when computing where a clip ends, so a sped-up clip followed by a transition reported a false `SAME_TRACK_OVERLAP`, and a slowed clip that really ran into the next one was not caught. Clip length now divides by constant speed or integrates a speed ramp. EDL 1.0 is unchanged.

## 2026-12-10 — Audit follow-up

- Add `tools/test_end_to_end.py`: one happy path through media evidence, skill retrieval, EDL validation, render, verify, evidence contact sheet and a check that both source clips appear in the right order in the finished file.
- Document the renderer's real safety behaviour and its limits in `render/README.md`.
- Remove stale "prepared locally" wording from the Cutaways and B-Roll status file.

## 2026-12-10 — Perception bundles

- Add `perception/` (`omniedit-perceive`): contact sheets with time labels, waveform and spectrogram pictures, EBU R128 loudness, per-second level line, level jumps and optional SRT/VTT subtitles in one reviewable bundle. Separate package; not a skill.

## 2026-12-09 — Render fix

- Fix: `omniedit-render render` crashed after rendering (exit 1, traceback) for any EDL containing a transition, because the report held tuple dictionary keys. Reports and worker payloads now use `"from->to"` keys.

## 2026-12-07 — Merged follow-up work (PRs #15–#21)

- PR #15 — Use bare skill names for scaffold distributions.
- PR #16 — Upgrade GitHub Actions to current major releases.
- PR #17 — Enforce one skill directory per pull request.
- PR #18 — Add per-skill review pack reporting.
- PR #19 — Test: do not hard-code the catalog skill count.
- PR #20 — Add cut-side audio and face measurement command.
- PR #21 — docs: make the main README user-focused.

## 2026-12-04 — Phase 3 Creative Brain and EDL (complete)

- Added the installable omniedit-brain package and versioned EDL 1.0 schema.
- Added source-referenced video, audio, still and graphic clip records with independent source/timeline timebases, tracks, editorial intent, rationale, and evidence provenance.
- Added optional audio-to-picture provenance links to represent J-cut/L-cut timing without conflating picture and sound edits.
- Added deterministic validation for source references, source bounds, timing, duplicate IDs, same-track overlaps, and declared timeline duration.
- Added EDL summary and validation CLI; the package does not select cuts, modify source media, or render output.
- Added bounded BM25 retrieval over the catalogued skill library, returning ranked skill metadata and relevant section headings instead of loading every SKILL.md into model context.
- Added the `omniedit-skills` CLI, path-traversal protection, and synthetic retrieval/CLI acceptance tests.
- Added a structured editorial-plan contract and deterministic plan-to-EDL compiler, preserving authored clip choices, rationale, evidence provenance, assumptions and unresolved questions.
- Added the `omniedit-plan` CLI, documentary plan example, compiler tests and CI smoke validation. The compiler does not choose shots or infer timings.
- Added synthetic acceptance tests, example EDL, wheel-schema verification, and CI integration.
- Integrated Creative Brain tests into the aggregate repository test runner.

GitHub Actions acceptance passed on run #140: shared foundation, media and brain tests, wheel/schema checks, repository tooling, and all catalogued skill suites. Phase 3 was subsequently merged to main.

## 2026-12-04 — Phase 1 Shared Foundation

- Added the installable omniedit-common package with shared Shot, Transition, Timeline, Finding, and Report contracts.
- Added timeline validation, legacy seconds-field adaptation, frame/time conversion, report rendering, and reusable CLI helpers.
- Packaged JSON Schemas inside the Python distribution and exposed resource accessors.
- Made the Timeline schema self-contained with an embedded Shot definition.
- Added common-package tests, wheel-content checks, and CI coverage for the shared foundation.
- Extended the root test runner to include common foundation tests.
- Centralized JSON report serialization across all catalogued skills while preserving skill-specific Markdown reports.
- Added a hash-based regression test that rejects byte-identical report/timeline engine copies.
- Added Python distribution metadata and documented import-package names for all catalogued skills.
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
- Final GitHub Actions acceptance: shared package/tooling validation and all catalogued skill test suites passed on commit `28650c9`.


## 2026-12-04 — Phase 2 Media Understanding (complete)

- Added the installable omniedit-media package with FFprobe metadata, FFmpeg scene candidates, audio signal measurements, and optional OpenCV visual/motion metrics.
- Added evidence-preserving adapters for seven existing skill workflows and a versioned, wheel-packaged evidence schema.
- Rebased Phase 2 implementation onto a clean branch from the latest Phase 1 `main` foundation rather than merging the diverged prototype branch.
- Added FFmpeg-backed synthetic media tests, package/wheel checks, and media-suite integration into GitHub Actions and the aggregate test runner.
- Hardened source-preservation checks, input validation, weighted audio RMS, and onset peak counting.
- Verified generated scene timelines against the shared Phase 1 Timeline model.
- GitHub Actions acceptance passed: media tests, common tests, repository tooling, and all catalogued skill suites (PR validation run #102).

- Final GitHub Actions run #178 passed, including the plan compilation smoke test, all common/media/brain tests, wheel/schema checks, repository tooling, and all catalogued skill suites.
- Merged Phase 3 PR #2 to `main` with squash commit `4b13e06ed4d66fbae7399ec526554149f97f2c64`.

