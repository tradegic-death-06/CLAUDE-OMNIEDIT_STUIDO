# Security Policy

OMNIEDIT STUDIO is a library of editing skills plus local tooling (media analysis, an EDL
renderer, a CI render worker and a community-data validator). It does not run a hosted
service and it stores no user accounts.

## Reporting a vulnerability

Please do **not** open a public issue for a security problem.

1. Use GitHub's private vulnerability reporting for this repository
   (Security tab, "Report a vulnerability"), if it is enabled.
2. If it is not enabled, open a public issue titled "Security contact request" that
   contains **no technical details**, and the owner will arrange a private channel.

Include the affected file or workflow, what an attacker could do, and steps to reproduce.

## What is in scope

- Code execution through a pull request, fork, community recipe or workflow input.
- Reading or writing files outside the intended directory (path traversal, symlinks).
- Secrets, tokens or credentials exposed in the repository, logs or artifacts.
- Bypassing the data-only rule for `community/` or the owner-only rule for the render worker.
- Retrieval, validator or renderer behaviour that silently ignores a rule it claims to enforce.

## What is out of scope

- Findings that need the repository owner's own credentials.
- Missing features that the documentation already lists as unsupported.
- Quality opinions about an individual skill's editorial advice.

## Secrets

Never commit tokens, keys, `.env` files or media that you do not own. Push protection
and secret scanning are expected to be enabled on this repository. If a secret is
committed by mistake, revoke it first, then report it; deleting the commit alone is not
enough.

## Supported versions

Only the default branch (`main`) receives fixes.
