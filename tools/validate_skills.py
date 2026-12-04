#!/usr/bin/env python3
"""Validate skill packages against the machine-readable repository catalog."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "video-editing"
CATALOG_PATH = ROOT / "skill-catalog.json"


def fail(message: str, errors: list[str]) -> None:
    errors.append(message)


def read_frontmatter(path: Path, errors: list[str]) -> dict[str, str] | None:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        fail(f"{path.relative_to(ROOT)}: missing YAML frontmatter opening delimiter", errors)
        return None
    try:
        end = lines.index("---", 1)
    except ValueError:
        fail(f"{path.relative_to(ROOT)}: missing YAML frontmatter closing delimiter", errors)
        return None
    values: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            fail(f"{path.relative_to(ROOT)}: malformed frontmatter line: {line!r}", errors)
            continue
        key, value = line.split(":", 1)
        values[key.strip()] = value.strip().strip("\"'")
    for key in ("name", "description"):
        if not values.get(key):
            fail(f"{path.relative_to(ROOT)}: frontmatter field {key!r} is missing or empty", errors)
    return values


def load_catalog(errors: list[str]) -> list[dict]:
    try:
        data = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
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


def main() -> int:
    errors: list[str] = []
    catalog = load_catalog(errors)
    catalog_by_path = {item.get("path"): item for item in catalog if isinstance(item.get("path"), str)}
    actual_dirs = sorted(p for p in SKILL_ROOT.iterdir() if p.is_dir()) if SKILL_ROOT.exists() else []
    actual_paths = {p.relative_to(ROOT).as_posix() for p in actual_dirs if (p / "SKILL.md").is_file()}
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
            fail(f"{directory.relative_to(ROOT)}: skill directory has no SKILL.md", errors)
            continue
        skill_count += 1
        frontmatter = read_frontmatter(skill_doc, errors)
        if frontmatter is not None and frontmatter.get("name") != directory.name:
            fail(f"{skill_doc.relative_to(ROOT)}: name {frontmatter.get('name')!r} does not match directory {directory.name!r}", errors)
        tests = list((directory / "tests").glob("test_*.py")) if (directory / "tests").is_dir() else []
        if not tests:
            fail(f"{directory.relative_to(ROOT)}: no tests/test_*.py files found", errors)
        test_count += len(tests)

        entry = catalog_by_path.get(directory.relative_to(ROOT).as_posix())
        if entry:
            project_file = directory / "pyproject.toml"
            readme_file = directory / "README.md"
            if not project_file.is_file():
                fail(f"{directory.relative_to(ROOT)}: missing pyproject.toml", errors)
            else:
                project_text = project_file.read_text(encoding="utf-8")
                match = re.search(r'^name\s*=\s*"([^"]+)"', project_text, re.MULTILINE)
                if not match or match.group(1) != entry.get("distribution"):
                    fail(f"{project_file.relative_to(ROOT)}: project distribution does not match catalog", errors)
                package = entry.get("package")
                if isinstance(package, str) and package not in project_text:
                    fail(f"{project_file.relative_to(ROOT)}: import package is not declared in setuptools configuration", errors)
            package = entry.get("package")
            for doc in (readme_file, skill_doc):
                if not doc.is_file() or not isinstance(package, str) or package not in doc.read_text(encoding="utf-8"):
                    fail(f"{doc.relative_to(ROOT)}: documented Python package {package!r} is missing", errors)

    json_files = sorted(ROOT.rglob("*.json"))
    schema_files = [path for path in json_files if path.name.endswith(".schema.json")]
    for path in json_files:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            fail(f"{path.relative_to(ROOT)}: invalid JSON: {exc}", errors)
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
                fail(f"{path.relative_to(ROOT)}: invalid JSON Schema: {exc}", errors)

    if errors:
        print("SKILL VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"SKILL VALIDATION PASSED: {skill_count} skills, {test_count} test modules, {len(json_files)} JSON files, {len(schema_files)} JSON Schemas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
