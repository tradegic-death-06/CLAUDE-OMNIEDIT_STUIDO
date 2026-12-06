#!/usr/bin/env python3
"""Scaffold one video-editing skill after the previous skills pass quality and tests."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT_NAME = "video-editing"
CATALOG_NAME = "skill-catalog.json"


def run_skill_tests(skill_dir: Path, root: Path) -> tuple[bool, str]:
    test_dir = skill_dir / "tests"
    test_files = list(test_dir.glob("test_*.py")) if test_dir.is_dir() else []
    if not test_files:
        return False, f"{skill_dir.name}: no tests/test_*.py files"
    env = os.environ.copy()
    import_paths = [skill_dir, skill_dir / "scripts", skill_dir / "src", root / "common" / "src"]
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = os.pathsep.join(
        [str(path) for path in import_paths if path.exists()] + ([existing] if existing else [])
    )
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", str(test_dir)],
            cwd=root, env=env, capture_output=True, text=True, timeout=180, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"{skill_dir.name}: could not complete tests: {exc}"
    output = (result.stdout + "\n" + result.stderr).strip()
    return result.returncode == 0, output[-5000:]


def scaffold_gate(
    root: Path | str = ROOT,
    test_runner: Callable[[Path, Path], tuple[bool, str]] = run_skill_tests,
) -> list[str]:
    """Block the next scaffold until all registered skills are complete and tested."""
    from lint_skill_quality import lint_repository

    root_path = Path(root).resolve()
    result = lint_repository(root_path)
    errors = list(result["errors"])
    if errors:
        return ["Existing skills have quality-lint errors:"] + errors
    try:
        catalog = json.loads((root_path / CATALOG_NAME).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return [f"Cannot load skill catalog for scaffold gate: {exc}"]
    for entry in catalog.get("skills", []):
        skill_dir = root_path / entry["path"]
        passed, output = test_runner(skill_dir, root_path)
        if not passed:
            errors.append(f"{entry['name']}: tests failed; next skill is blocked\n{output}")
    return errors


def create_skill(
    name: str,
    *,
    root: Path | str = ROOT,
    test_runner: Callable[[Path, Path], tuple[bool, str]] = run_skill_tests,
) -> Path:
    root_path = Path(root).resolve()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError("Use a lowercase hyphenated skill slug, e.g. demo-skill")
    skill_root = root_path / SKILL_ROOT_NAME
    target = skill_root / name
    if target.exists():
        raise FileExistsError(f"Skill already exists: {target}")
    catalog_path = root_path / CATALOG_NAME
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("skills"), list):
        raise ValueError("skill-catalog.json must contain a skills array")
    if any(isinstance(item, dict) and item.get("name") == name for item in data["skills"]):
        raise FileExistsError(f"Skill is already registered: {name}")
    gate_errors = scaffold_gate(root_path, test_runner=test_runner)
    if gate_errors:
        raise RuntimeError("Scaffold blocked until the previous skills pass:\n- "
                           + "\n- ".join(gate_errors))

    package = name.replace("-", "_")
    distribution = f"omniedit-{name}"
    title = name.replace("-", " ").title()
    target.mkdir(parents=True)
    (target / "tests").mkdir()
    (target / "schemas").mkdir()
    (target / package).mkdir()
    (target / package / "__init__.py").write_text('"""Skill package."""\n', encoding="utf-8")
    (target / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: TODO: write a specific description of this skill, its inputs, and when to use it.\n---\n\n"
        f"# {title}\n\n"
        "## Purpose\n\nTODO: Define the distinct editorial problem, intended outcome, and boundaries.\n\n"
        "## Workflow\n\nTODO: Specify the decision process, ordered steps, branches, and review criteria.\n\n"
        "## Input contract\n\nTODO: Define required fields, types, units, validation, and missing-data behaviour.\n\n"
        "## Executable implementation\n\nTODO: Add real Python/API/CLI examples that run against this skill's implementation.\n\n"
        "## Editorial review and safeguards\n\nTODO: Define diagnostics, failure cases, human review, and safety constraints.\n\n"
        "## Limitations\n\nTODO: State what the implementation cannot infer, inspect, or guarantee.\n",
        encoding="utf-8",
    )
    (target / "README.md").write_text(
        f"# {title}\n\nDistribution: {distribution}; Python import package: {package}.\n\n"
        "Install from this directory with python -m pip install -e ../../common "
        "followed by python -m pip install -e .\n", encoding="utf-8",
    )
    (target / "pyproject.toml").write_text(
        "[build-system]\nrequires = [\"setuptools>=68\", \"wheel\"]\n"
        "build-backend = \"setuptools.build_meta\"\n\n"
        "[project]\n"
        f'name = "{distribution}"\n'
        'version = "0.1.0"\n'
        'requires-python = ">=3.10"\n'
        "dependencies = []\n\n"
        "[tool.setuptools.packages.find]\n"
        f'include = ["{package}*"]\n', encoding="utf-8",
    )
    (target / "schemas" / "input.schema.json").write_text(
        '{"$schema":"https://json-schema.org/draft/2020-12/schema","type":"object"}\n',
        encoding="utf-8",
    )
    (target / "tests" / "test_smoke.py").write_text(
        "from pathlib import Path\n\n"
        "def test_scaffold_has_skill_doc():\n"
        "    assert Path(__file__).parents[1].joinpath('SKILL.md').is_file()\n",
        encoding="utf-8",
    )
    data["skills"].append({
        "name": name, "path": f"{SKILL_ROOT_NAME}/{name}",
        "distribution": distribution, "package": package,
    })
    data["skills"].sort(key=lambda item: item["name"])
    catalog_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return target


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    try:
        path = create_skill(args.name, root=args.root)
    except (ValueError, FileExistsError, RuntimeError, OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    print(f"Created {path.relative_to(Path(args.root).resolve())}")
    print("The SKILL.md intentionally contains TODO markers. Complete it, lint it, and pass its tests before scaffolding the next skill.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
