#!/usr/bin/env python3
"""Create a validator-compatible OMNIEDIT video-editing skill scaffold."""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = ROOT / "video-editing"

def create_skill(name):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError("Use a lowercase hyphenated skill slug, e.g. demo-skill")
    target = SKILL_ROOT / name
    if target.exists():
        raise FileExistsError(f"Skill already exists: {target}")
    package = name.replace("-", "_")
    (target / "tests").mkdir(parents=True)
    (target / "schemas").mkdir()
    (target / package).mkdir()
    (target / package / "__init__.py").write_text('"""Skill package."""' + chr(10), encoding="utf-8")
    (target / "SKILL.md").write_text(
        f"---{chr(10)}name: {name}{chr(10)}description: Analyze {name} editing workflows using supplied project metadata.{chr(10)}---{chr(10)}{chr(10)}"
        f"# {name.replace('-', ' ').title()}{chr(10)}{chr(10)}Use the shared omniedit-common contracts for timelines and reports.{chr(10)}", encoding="utf-8")
    (target / "README.md").write_text(
        f"# {name.replace('-', ' ').title()}{chr(10)}{chr(10)}Python package: {package}. Install shared contracts with python -m pip install -e ./common.{chr(10)}", encoding="utf-8")
    (target / "pyproject.toml").write_text(
        "[build-system]" + chr(10) + 'requires = ["setuptools>=68"]' + chr(10) + 'build-backend = "setuptools.build_meta"' + chr(10) + chr(10) +
        "[project]" + chr(10) + f'name = "omniedit-{name}"' + chr(10) + 'version = "0.1.0"' + chr(10) + 'requires-python = ">=3.10"' + chr(10) + 'dependencies = ["omniedit-common==0.1.0"]' + chr(10), encoding="utf-8")
    (target / "schemas" / "input.schema.json").write_text('{"$schema":"https://json-schema.org/draft/2020-12/schema","type":"object"}' + chr(10), encoding="utf-8")
    (target / "tests" / "test_smoke.py").write_text(
        "from pathlib import Path" + chr(10) + "def test_scaffold_has_skill_doc():" + chr(10) + "    assert Path(__file__).parents[1].joinpath('SKILL.md').is_file()" + chr(10), encoding="utf-8")
    return target

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    args = parser.parse_args(argv)
    try:
        path = create_skill(args.name)
    except (ValueError, FileExistsError) as exc:
        parser.error(str(exc))
    print(f"Created {path.relative_to(ROOT)}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
