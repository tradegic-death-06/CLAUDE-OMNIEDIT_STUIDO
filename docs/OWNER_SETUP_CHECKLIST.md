# Owner setup checklist (GitHub settings)

The files in this repository enforce rules at the code level. The settings below can
only be changed in GitHub's web interface by the repository owner. Tick each item after
doing it. Paths are in **Settings** of the repository.

## Branch protection for `main` (Settings, Branches, Add rule, `main`)

- [ ] Require a pull request before merging (required approvals can stay at 0 for a
      solo owner).
- [ ] Require status checks to pass before merging; select **`validate`**.
      Do not select the per-skill `test (...)` jobs: their names change as the catalog grows.
- [ ] Require conversation resolution before merging.
- [ ] Do not allow force pushes.
- [ ] Do not allow deletions.
- [ ] Include administrators (so that even the owner's token cannot push straight to `main`).
- [ ] Optional: require review from Code Owners (see `.github/CODEOWNERS`).

## Actions (Settings, Actions, General)

- [ ] Fork pull request workflows from outside collaborators: **Require approval for all
      outside collaborators**.
- [ ] Workflow permissions: **Read repository contents and packages permissions**.
- [ ] Leave "Allow GitHub Actions to create and approve pull requests" **off**.
- [ ] Actions permissions: allow only GitHub-owned and verified-creator actions (the
      workflows pin every action by version).
- [ ] Repository variable `OMNIEDIT_RENDER_ALLOWED_HOSTS` (Settings, Secrets and variables,
      Actions, Variables): set it to the hosts the render worker may download from.

## Security (Settings, Code security)

- [ ] Secret scanning: enabled.
- [ ] Push protection: enabled.
- [ ] Private vulnerability reporting: enabled (referenced by `SECURITY.md`).
- [ ] Dependabot alerts and Dependabot security updates: enabled.

## Merge settings (Settings, General, Pull Requests)

- [ ] Leave **Automatically delete head branches** off while stacked pull requests are
      open; turn it on afterwards.
- [ ] Leave **Allow auto-merge** off.

## After any change

Open a harmless test pull request from a fork or a branch and confirm that: a failing
`validate` blocks the merge, and a direct push to `main` is refused.
