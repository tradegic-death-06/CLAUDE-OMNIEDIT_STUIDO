#!/usr/bin/env python3
"""Integration check for the one-skill-at-a-time TODO scaffold."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from new_skill import create_skill


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="omniedit-scaffold-") as temporary:
        root = Path(temporary)
        (root / "video-editing").mkdir()
        (root / "skill-catalog.json").write_text(
            json.dumps({"schema_version": 1, "skills": []}), encoding="utf-8"
        )
        first = create_skill(
            "first-skill", root=root,
            test_runner=lambda skill_dir, project_root: (True, "no prior skills"),
        )
        document = (first / "SKILL.md").read_text(encoding="utf-8")
        assert "TODO:" in document
        assert (first / "tests" / "test_smoke.py").is_file()
        readme = (first / "README.md").read_text(encoding="utf-8")
        pyproject = (first / "pyproject.toml").read_text(encoding="utf-8")
        assert "Distribution: first-skill;" in readme
        assert 'name = "first-skill"' in pyproject
        catalog = json.loads((root / "skill-catalog.json").read_text(encoding="utf-8"))
        assert [entry["name"] for entry in catalog["skills"]] == ["first-skill"]
        assert catalog["skills"][0]["distribution"] == "first-skill"
        try:
            create_skill(
                "second-skill", root=root,
                test_runner=lambda skill_dir, project_root: (True, "tests passed"),
            )
        except RuntimeError as exc:
            assert "TODO/placeholder marker found" in str(exc)
        else:
            raise AssertionError("second scaffold was allowed while first skill had TODOs")
        assert not (root / "video-editing" / "second-skill").exists()
    print("SCAFFOLD QUALITY-GATE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
