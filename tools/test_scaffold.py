#!/usr/bin/env python3
"""Exercise new_skill.py against the live validator, then remove the temporary skill."""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "skill-catalog.json"
TEMP_NAME = "demo-skill"


def main() -> int:
    target = ROOT / "video-editing" / TEMP_NAME
    if target.exists():
        raise SystemExit(f"Refusing to overwrite existing path: {target}")
    from new_skill import create_skill
    from validate_skills import main as validate

    created = False
    try:
        create_skill(TEMP_NAME)
        created = True
        required = [
            target / "SKILL.md", target / "README.md", target / "pyproject.toml",
            target / "tests" / "test_smoke.py", target / "schemas" / "input.schema.json",
            target / TEMP_NAME.replace("-", "_") / "__init__.py",
        ]
        missing = [str(path.relative_to(ROOT)) for path in required if not path.is_file()]
        if missing:
            raise AssertionError("Scaffold is missing: " + ", ".join(missing))
        if validate() != 0:
            raise AssertionError("Generated scaffold did not pass repository validation")
        print("SCAFFOLD TEST PASSED")
        return 0
    finally:
        if created:
            shutil.rmtree(target, ignore_errors=True)
            data = json.loads(CATALOG.read_text(encoding="utf-8"))
            data["skills"] = [item for item in data["skills"] if item.get("name") != TEMP_NAME]
            CATALOG.write_text(json.dumps(data, indent=2) + chr(10), encoding="utf-8")
            if target.exists() or any(item.get("name") == TEMP_NAME for item in data["skills"]):
                raise AssertionError("Temporary demo-skill scaffold was not fully removed")


if __name__ == "__main__":
    raise SystemExit(main())
