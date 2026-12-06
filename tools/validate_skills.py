#!/usr/bin/env python3
"""Validate skill packages against the machine-readable repository catalog."""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {
    ".git", ".omniedit-cache", ".venv", "venv", "node_modules",
    "__pycache__", ".pytest_cache", "build", "dist",
}


def fail(message: str, errors: list[str]) -> None:
    errors.append(message)


def read_frontmatter(path: Path, root: Path, errors: list[str]) -> dict[str, str] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        fail(f"{path.relative_to(root)}: cannot read SKILL.md: {exc}", errors)
        return None
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        fail(f"{path.relative_to(root)}: missing YAML frontmatter opening delimiter", errors)
        return None
    try:
        end = lines.index("---", 1)
    except ValueError:
        fail(f"{path.relative_to(root)}: missing YAML frontmatter closing delimiter", errors)
        return None
    values: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            fail(f"{path.relative_to(root)}: malformed frontmatter line: {line!r}", errors)
            continue
        key, value = line.split(":", 1)
        values[key.strip()] = value.strip().strip(chr(34) + chr(39))
    for key in ("name", "description"):
        if not values.get(key):
            fail(f"{path.relative_to(root)}: frontmatter field {key!r} is missing or empty", errors)
    return values


def load_catalog(root: Path, errors: list[str]) -> list[dict]:
    catalog_path = root / "skill-catalog.json"
    try:
        data = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        fail(f"skill-catalog.json: cannot load catalog: {exc}", errors)
        return []
    if not isinstance(data, dict) or data.get("schema_version") != 1 or not isinstance(data.get("skills"), list):
        fail("skill-catalog.json: expected schema_version 1 and a skills array", errors)
        return []
    entries = data["skills"]
    names, paths = set(), set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            fail(f"skill-catalog.json: skills[{index}] must be an object", errors)
            continue
        for key in ("name", "path", "distribution", "package"):
            if not isinstance(entry.get(key), str) or not entry[key].strip():
                fail(f"skill-catalog.json: skills[{index}].{key} must be non-empty text", errors)
        name, path = entry.get("name"), entry.get("path")
        if isinstance(name, str):
            if name in names:
                fail(f"skill-catalog.json: duplicate skill name {name!r}", errors)
            names.add(name)
        if isinstance(path, str):
            if path in paths:
                fail(f"skill-catalog.json: duplicate skill path {path!r}", errors)
            paths.add(path)
        package = entry.get("package")
        if isinstance(package, str) and not re.fullmatch(r"[a-z][a-z0-9_]*", package):
            fail(f"skill-catalog.json: invalid Python package name {package!r}", errors)
        if isinstance(name, str) and isinstance(path, str) and path != f"video-editing/{name}":
            fail(f"skill-catalog.json: {name!r} must map to video-editing/{name}", errors)
    return [item for item in entries if isinstance(item, dict)]


def _json_files(root: Path):
    """Walk only repository source/data directories; skip caches and build trees."""
    for directory, child_dirs, filenames in os.walk(root):
        child_dirs[:] = sorted(name for name in child_dirs if name not in EXCLUDED_DIRS)
        for filename in filenames:
            if filename.lower().endswith(".json"):
                yield Path(directory) / filename


def _direct_skill_dirs(skill_root: Path, root: Path, errors: list[str]) -> list[Path]:
    if not skill_root.exists():
        return []
    result = []
    try:
        with os.scandir(skill_root) as entries:
            for entry in entries:
                if entry.is_symlink():
                    fail(f"{Path(entry.path).relative_to(root)}: skill directories cannot be symlinks", errors)
                elif entry.is_dir(follow_symlinks=False):
                    result.append(Path(entry.path))
    except OSError as exc:
        fail(f"video-editing/: cannot enumerate skill directories: {exc}", errors)
    return sorted(result)


def validate_root(root: Path | str = ROOT) -> dict:
    root = Path(root).resolve()
    errors: list[str] = []
    skill_root = root / "video-editing"
    catalog = load_catalog(root, errors)
    catalog_by_path = {item.get("path"): item for item in catalog if isinstance(item.get("path"), str)}
    actual_dirs = _direct_skill_dirs(skill_root, root, errors)
    actual_paths = {
        p.relative_to(root).as_posix() for p in actual_dirs
        if (p / "SKILL.md").is_file()
    }
    if not actual_paths:
        fail("No skill directories with SKILL.md were found under video-editing/", errors)
    if not catalog:
        fail("skill-catalog.json contains no registered skills", errors)
    catalog_paths = set(catalog_by_path)
    for missing in sorted(actual_paths - catalog_paths):
        fail(f"{missing}: skill is missing from skill-catalog.json", errors)
    for stale in sorted(catalog_paths - actual_paths):
        fail(f"skill-catalog.json: catalog entry has no SKILL.md at {stale}", errors)

    skill_count = 0
    test_count = 0
    for directory in actual_dirs:
        skill_doc = directory / "SKILL.md"
        if not skill_doc.is_file():
            fail(f"{directory.relative_to(root)}: skill directory has no SKILL.md", errors)
            continue
        skill_count += 1
        frontmatter = read_frontmatter(skill_doc, root, errors)
        if frontmatter is not None and frontmatter.get("name") != directory.name:
            fail(f"{skill_doc.relative_to(root)}: name {frontmatter.get('name')!r} does not match directory {directory.name!r}", errors)
        tests_dir = directory / "tests"
        tests = []
        if tests_dir.is_dir():
            try:
                with os.scandir(tests_dir) as test_entries:
                    tests = [entry.name for entry in test_entries
                             if entry.is_file(follow_symlinks=False)
                             and entry.name.startswith("test_") and entry.name.endswith(".py")]
            except OSError as exc:
                fail(f"{tests_dir.relative_to(root)}: cannot enumerate tests: {exc}", errors)
        if not tests:
            fail(f"{directory.relative_to(root)}: no tests/test_*.py files found", errors)
        test_count += len(tests)

        entry = catalog_by_path.get(directory.relative_to(root).as_posix())
        if entry:
            project_file = directory / "pyproject.toml"
            readme_file = directory / "README.md"
            if not project_file.is_file():
                fail(f"{directory.relative_to(root)}: missing pyproject.toml", errors)
            else:
                try:
                    project_text = project_file.read_text(encoding="utf-8")
                except (OSError, UnicodeError) as exc:
                    fail(f"{project_file.relative_to(root)}: cannot read project metadata: {exc}", errors)
                    project_text = ""
                match = re.search(r'^name\s*=\s*"([^"]+)"', project_text, re.MULTILINE)
                if not match or match.group(1) != entry.get("distribution"):
                    fail(f"{project_file.relative_to(root)}: project distribution does not match catalog", errors)
                package = entry.get("package")
                if isinstance(package, str) and package not in project_text:
                    fail(f"{project_file.relative_to(root)}: import package is not declared in setuptools configuration", errors)
            package = entry.get("package")
            for doc in (readme_file, skill_doc):
                try:
                    text = doc.read_text(encoding="utf-8") if doc.is_file() else ""
                except (OSError, UnicodeError):
                    text = ""
                if not text or not isinstance(package, str) or package not in text:
                    fail(f"{doc.relative_to(root)}: documented Python package {package!r} is missing", errors)

    json_files = sorted(_json_files(root))
    schema_files = [path for path in json_files if path.name.endswith(".schema.json")]
    for path in json_files:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            fail(f"{path.relative_to(root)}: invalid JSON: {exc}", errors)
    try:
        from jsonschema.validators import validator_for
    except ImportError:
        fail("Missing development dependency 'jsonschema'; install requirements-dev.txt", errors)
    else:
        for path in schema_files:
            try:
                schema = json.loads(path.read_text(encoding="utf-8"))
                validator_for(schema).check_schema(schema)
            except Exception as exc:
                fail(f"{path.relative_to(root)}: invalid JSON Schema: {exc}", errors)

    return {
        "passed": not errors, "errors": errors, "skill_count": skill_count,
        "test_count": test_count, "json_count": len(json_files),
        "schema_count": len(schema_files),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT,
                        help="repository root (defaults to this script's repository)")
    args = parser.parse_args(argv)
    result = validate_root(args.root)
    if result["errors"]:
        print("SKILL VALIDATION FAILED")
        for error in result["errors"]:
            print(f"- {error}")
        return 1
    print(f"SKILL VALIDATION PASSED: {result['skill_count']} skills, "
          f"{result['test_count']} test modules, {result['json_count']} JSON files, "
          f"{result['schema_count']} JSON Schemas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
