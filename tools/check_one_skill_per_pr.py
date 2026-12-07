#!/usr/bin/env python3
"""Reject pull requests that modify more than one skill directory."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=False,
    )
    if result.returncode:
        detail = result.stderr.strip()
        raise RuntimeError(detail or "Git command failed")
    return result.stdout


def _skill_roots(root: Path, ref: str) -> set[str]:
    """Find every directory containing SKILL.md at a Git ref."""
    listing = _git(root, "ls-tree", "-r", "--name-only", ref)
    return {
        str(Path(path).parent).replace("\\", "/")
        for path in listing.splitlines()
        if Path(path).name == "SKILL.md"
    }


def changed_skill_directories(
    root: Path | str, base: str, head: str = "HEAD",
) -> tuple[list[str], set[str]]:
    """Return changed paths and skill roots touched on either side of the diff."""
    root_path = Path(root).resolve()
    changed = [
        path for path in _git(
            root_path, "diff", "--name-only", "--no-renames", f"{base}...{head}"
        ).splitlines() if path
    ]
    roots = _skill_roots(root_path, base) | _skill_roots(root_path, head)
    touched: set[str] = set()
    for changed_path in changed:
        parent = Path(changed_path).parent
        while str(parent) not in {"", "."}:
            normalized = parent.as_posix()
            if normalized in roots:
                touched.add(normalized)
                break
            parent = parent.parent
    return changed, touched


def validate_one_skill_per_pr(
    root: Path | str, base: str, head: str = "HEAD",
) -> list[str]:
    """Return policy errors; repository-level tooling may accompany one skill."""
    try:
        changed, skills = changed_skill_directories(root, base, head)
    except (OSError, RuntimeError) as exc:
        return [f"Could not inspect changed files: {exc}"]
    if len(skills) > 1:
        return [
            "A pull request may change at most one skill directory; found "
            + ", ".join(sorted(skills))
        ]
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True,
                        help="base ref, normally origin/<pull-request base>")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    errors = validate_one_skill_per_pr(args.repo_root, args.base, args.head)
    if errors:
        for error in errors:
            print(f"one-skill-per-PR: {error}", file=sys.stderr)
        return 1
    print("One-skill-per-PR check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
