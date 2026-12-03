#!/usr/bin/env python3
"""Validate the repository's Claude skill packages and structured resources."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "video-editing"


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


def main() -> int:
    errors: list[str] = []
    skill_dirs = sorted(p for p in SKILL_ROOT.iterdir() if p.is_dir()) if SKILL_ROOT.exists() else []
    if not skill_dirs:
        fail("No skill directories found under video-editing/", errors)

    skill_count = 0
    test_count = 0
    for directory in skill_dirs:
        skill_doc = directory / "SKILL.md"
        if not skill_doc.is_file():
            fail(f"{directory.relative_to(ROOT)}: skill directory has no SKILL.md", errors)
            continue
        skill_count += 1
        frontmatter = read_frontmatter(skill_doc, errors)
        if frontmatter is not None and frontmatter.get("name") != directory.name:
            fail(
                f"{skill_doc.relative_to(ROOT)}: name {frontmatter.get('name')!r} "
                f"does not match directory {directory.name!r}",
                errors,
            )
        tests = list((directory / "tests").glob("test_*.py")) if (directory / "tests").is_dir() else []
        if not tests:
            fail(f"{directory.relative_to(ROOT)}: no tests/test_*.py files found", errors)
        test_count += len(tests)

    json_files = sorted(ROOT.rglob("*.json"))
    schema_files = [p for p in json_files if p.name.endswith(".schema.json")]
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
            except Exception as exc:  # report schema errors rather than hiding them
                fail(f"{path.relative_to(ROOT)}: invalid JSON Schema: {exc}", errors)

    if errors:
        print("SKILL VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        return 1

    print(
        "SKILL VALIDATION PASSED: "
        f"{skill_count} skills, {test_count} test modules, "
        f"{len(json_files)} JSON files, {len(schema_files)} JSON Schemas"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
