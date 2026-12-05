# Safe CI Render Worker

This is an owner-operated GitHub Actions job, not a public rendering service. It runs only through `workflow_dispatch` and only when the dispatch actor is the repository owner. The workflow grants `contents: read`, does not use repository secrets, disables checkout credential persistence, does not log tokens, and uploads results only to the current GitHub Actions run artifact.

## Dispatch contract

- Supply an EDL JSON URL over HTTPS. The host must match an exact entry in the allowlist.
- Default allowlist: `github.com`, `raw.githubusercontent.com`, `objects.githubusercontent.com`, and `release-assets.githubusercontent.com`.
- The owner may set the repository variable `OMNIEDIT_RENDER_ALLOWED_HOSTS` to a comma-separated exact-host allowlist. Wildcards, IP addresses, userinfo, non-HTTPS schemes, non-default ports and Unicode host tricks are rejected.
- Every redirect and every source URL inside the EDL is checked against the same allowlist.
- Source downloads are bounded by the dispatch size cap. Each source and the final timeline are bounded by the duration cap.
- Quality is a strict enum: `visually_lossless` or `preview`. The worker never selects a worse CRF than the EDL itself requested.
- The output name is a restricted ASCII file stem, not a path.

The worker downloads the EDL and its referenced media into an isolated runner directory, validates the EDL, rewrites media references to local files, invokes the same fail-closed renderer, and writes a verification JSON report. Oversized outputs are split using the renderer's lossless keyframe-aware splitter.

## Security boundary

The worker does not execute user-provided shell, scripts, or EDL expressions. GitHub dispatch values are passed through environment variables and parsed as data by `tools/render_worker.py`; no input or event value is interpolated into a `run:` script. It has no public endpoint, no secrets, no anonymous third-party upload, no write permission to repository contents, and no fork-code execution.
