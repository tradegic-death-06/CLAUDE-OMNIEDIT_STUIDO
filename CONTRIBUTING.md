# Contributing

These guidelines keep the skill library consistent, testable, and maintainable.

## Before changing a skill

- Confirm that the entry belongs to Animation or Video Editing.
- Check the approved source catalog before creating or renaming a skill.
- Do not invent, silently rename, merge, or remove catalog entries.
- Keep changes scoped to the approved skill or repository-level infrastructure that is required to validate it.

## Skill package requirements

- Keep each skill in its own category folder.
- Put a `SKILL.md` at the root of every installable skill directory.
- Include YAML frontmatter with a non-empty `name` and `description`.
- Set `name` to exactly the skill directory name.
- Keep the description specific to the skill's real capabilities and use cases.
- Keep executable code in source files such as `.py`; use `.json` for structured data, configuration, and schemas.
- Include tests and examples for the implemented behavior.
- Do not document media analysis, timeline editing, rendering, export, or NLE automation unless the capability exists and is tested.

## Validation before publication

From the repository root, install the pinned development dependencies and run the repository validator:

```bash
python -m pip install -r requirements-dev.txt
python tools/validate_skills.py
```

Run the complete suite from the repository root:

```bash
python tools/test_all_skills.py
```

The runner starts a separate pytest process from every skill directory so package-local imports remain isolated. GitHub Actions independently discovers all directories containing `SKILL.md`, validates the repository resources, compiles each skill's Python files, and runs each skill's tests in a separate matrix job.

For a clean-checkout acceptance pass, first install the repository's development and package dependencies and ensure FFmpeg plus the `omniedit-render` command are available on `PATH`, then run `python tools/acceptance_check.py`; the script installs nothing, runs repository validation and quality lint, executes the unit tests for every shared and catalogued package, generates a short synthetic audio/video clip, and runs render verification plus an evidence report, stopping at the first failure.

Do not commit Python bytecode, test caches, generated reports, or local media. Add deliberate small test fixtures under `tests/fixtures/` when they are required and suitable for version control.

## Skill review reports

Before requesting review, run `python tools/skill_review_pack.py <skill-name>` from the repository root. The report summarizes required-section coverage, section depth and concrete specifics, placeholder locations, skill-only quality lint, nearest skills, the skill's test result (with a 180-second timeout), and its public Python/CLI surface. The command exits non-zero if placeholders remain, lint fails, or the skill tests fail.

## Documentation quality

- Keep public README files accurate and focused on users.
- Separate internal release notes from user-facing instructions.
- Preserve the distinction between supplied annotations, measured metadata, inference, and editorial judgement.
- State unknowns and limitations explicitly.
- Update the relevant collection documentation when its structure changes.

## Changes

Keep changes focused, avoid duplicated implementation, preserve the integrity of the source catalogs, and verify the published revision rather than assuming a successful local test means CI or GitHub publication succeeded.
