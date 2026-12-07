from __future__ import annotations

import subprocess
from pathlib import Path

from check_one_skill_per_pr import changed_skill_directories, validate_one_skill_per_pr


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, check=True,
    )
    return result.stdout.strip()


def make_repo(tmp_path: Path) -> tuple[Path, str]:
    root = tmp_path
    git(root, "init", "-q")
    git(root, "config", "user.email", "tests@example.invalid")
    git(root, "config", "user.name", "Tests")
    (root / "README.md").write_text("base\n", encoding="utf-8")
    git(root, "add", "README.md")
    git(root, "commit", "-qm", "base")
    return root, git(root, "rev-parse", "HEAD")


def commit_change(root: Path, message: str) -> str:
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)
    return git(root, "rev-parse", "HEAD")


def add_skill(root: Path, name: str, filename: str = "SKILL.md") -> None:
    directory = root / "video-editing" / name
    directory.mkdir(parents=True, exist_ok=True)
    (directory / filename).write_text(f"{name}\n", encoding="utf-8")
    if filename != "SKILL.md":
        (directory / "SKILL.md").write_text(f"# {name}\n", encoding="utf-8")


def test_zero_skill_directories_allows_repository_level_changes(tmp_path):
    root, base = make_repo(tmp_path)
    (root / "tools").mkdir()
    (root / "tools" / "helper.py").write_text("pass\n", encoding="utf-8")
    head = commit_change(root, "tools only")
    changed, skills = changed_skill_directories(root, base, head)
    assert changed == ["tools/helper.py"]
    assert skills == set()
    assert validate_one_skill_per_pr(root, base, head) == []


def test_one_skill_directory_can_change_with_repository_tooling(tmp_path):
    root, base = make_repo(tmp_path)
    add_skill(root, "alpha")
    (root / "docs").mkdir()
    (root / "docs" / "guide.md").write_text("guide\n", encoding="utf-8")
    head = commit_change(root, "one skill and docs")
    changed, skills = changed_skill_directories(root, base, head)
    assert "video-editing/alpha/SKILL.md" in changed
    assert skills == {"video-editing/alpha"}
    assert validate_one_skill_per_pr(root, base, head) == []


def test_two_skill_directories_fail(tmp_path):
    root, base = make_repo(tmp_path)
    add_skill(root, "alpha")
    add_skill(root, "beta")
    head = commit_change(root, "two skills")
    errors = validate_one_skill_per_pr(root, base, head)
    assert len(errors) == 1
    assert "video-editing/alpha" in errors[0]
    assert "video-editing/beta" in errors[0]


def test_rename_across_skill_directories_counts_both_sides(tmp_path):
    root, base = make_repo(tmp_path)
    add_skill(root, "alpha")
    add_skill(root, "beta")
    (root / "video-editing" / "alpha" / "notes.md").write_text(
        "move me\n", encoding="utf-8"
    )
    commit_change(root, "add skills and source file")
    base = git(root, "rev-parse", "HEAD")
    source = root / "video-editing" / "alpha" / "notes.md"
    destination = root / "video-editing" / "beta" / "notes.md"
    source.rename(destination)
    head = commit_change(root, "move file across skills")
    changed, skills = changed_skill_directories(root, base, head)
    assert set(changed) == {
        "video-editing/alpha/notes.md", "video-editing/beta/notes.md"
    }
    assert skills == {"video-editing/alpha", "video-editing/beta"}
    assert validate_one_skill_per_pr(root, base, head)
