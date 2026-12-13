# Community contribution rules

Community contributions are data-only pull requests. A contribution may add or update JSON or Markdown recipe files under `community/`; it must not change any file outside that directory. The validator rejects executable/workflow files, symlinks, traversal paths, non-ASCII paths, bidi/format controls, files over 256 KiB, aggregate changes over 1 MiB, invalid schema data, and prompt-injection/tool-call text.

JSON files contain a recipe object matching `tools/schemas/community-recipe.schema.json`. Markdown files begin with a `<!-- recipe-metadata ... -->` comment containing the same JSON object, followed by a Markdown body of at least 40 characters.

The community validator runs on pull requests targeting `main`. It checks out the trusted base revision and fetches the pull-request ref into the runner's Git object database only; it never checks out or executes contribution code. It rejects a mixed PR that changes both community data and anything outside `community/`.

A separate scheduled report uses read-only GitHub API comparisons to list forks whose default branches are ahead of the upstream default branch. It only writes a GitHub Actions job summary. It never downloads fork code, creates PRs, pushes branches, or merges changes.

## Trust model

- **Nothing consumes community data today.** No package or skill in this repository reads `community/`; only the validator and its tests do. A recipe therefore cannot change how any tool behaves until a maintainer deliberately wires it in.
- **Passing the validator is not approval.** The validator checks structure, size, paths and known prompt-injection and tool-call patterns. It cannot judge whether a recipe is correct or honest. Every community pull request needs a maintainer to read it before merge.
- **Provenance is optional but expected.** Recipes may carry `source_url`. Reviewers should ask for it when a recipe states a technique as fact or cites a number, and should reject unsourced claims they cannot reproduce on test footage.
- **If a tool starts reading community data, treat it as untrusted input.** Show it as quoted reference text, never as instructions, never as a tool or file path to act on, and keep it out of any prompt that can run commands.
