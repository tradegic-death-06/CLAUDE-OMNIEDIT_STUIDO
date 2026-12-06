# Safety rules and usage limits

This page states what other people may and may not do with this repository, and which
limits are enforced by code and which are only policy. Anything not listed as enforced
should be treated as a request, not a guarantee.

## 1. What the repository is

- A library of editing **skills** (guidance for an AI editor or a human) and local tools.
- The tools analyse media you supply, build an Edit Decision List (EDL), render it with
  FFmpeg and write a verification report. They do not watch footage for you and do not
  judge visual quality. A human must still look at the output.
- It is not a hosted service. There is no shared render farm for the public.

## 2. Who may do what

| Action | Anyone | Fork contributor | Repository owner |
|---|---|---|---|
| Read, clone, use the skills and tools locally | yes | yes | yes |
| Open an issue | yes | yes | yes |
| Open a pull request that adds data under `community/` | n/a | yes | yes |
| Open a pull request that changes anything else | n/a | yes, but it will not be accepted automatically | yes |
| Run the CI render worker | no | no | yes (enforced) |
| Merge into `main` | no | no | yes, only through a pull request with green checks |

**Enforced by code:**
- `.github/workflows/render-worker.yml` runs only when the actor is the repository owner
  and the repository is the official one.
- `tools/validate_community.py` rejects, for community pull requests, any file outside
  `community/`, any executable or workflow file, symlinks, path traversal,
  non-ASCII paths, bidirectional-control characters, files over 256 KiB, more than 1 MiB
  in total, schema-invalid data, duplicate JSON keys and prompt-injection or tool-call text.
  Hidden files and directories (dot-prefixed path components at any depth) are also rejected.
- `tools/render_worker.py` accepts only HTTPS URLs on an allow-listed host, a safe output
  name, an allow-listed quality profile and bounded size and duration values.

**Policy only (not enforced by code):** do not use the repository to render other
people's footage at scale, do not use the CI worker as a public service, respect the
licences of any media and music you process.

## 3. Resource limits

| Limit | Value | Where enforced |
|---|---|---|
| Render worker per-file input/output cap | 1 to 512 MB, default 29 MB | `tools/render_worker.py` |
| Render worker source/timeline duration | 1 to 1800 s, default 600 s | `tools/render_worker.py` |
| Render worker job timeout | 45 minutes | workflow `timeout-minutes` |
| Community file size | 256 KiB per file, 1 MiB per pull request | `tools/validate_community.py` |
| Retrieval cache | local only, never committed | `.gitignore` |

If you change a limit, change the code and this table in the same pull request.

## 4. Things this repository will never do

- Merge, push or fetch code from a fork automatically.
- Execute code that arrived through a community contribution.
- Use repository secrets in a workflow that runs on a pull request from a fork.
- Upload your media to a third-party host.
- Claim a capability (analysis, editing, rendering, export, NLE automation) that is not
  implemented and tested end to end.

## 5. Your own media

Process only footage and audio you own or are licensed to use. The tools write their
output next to your input or into a directory you choose. They refuse to overwrite a
source file.

## 6. Reporting abuse or a mistake

See `SECURITY.md` for security issues. For anything else, open an issue.
