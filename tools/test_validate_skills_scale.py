from __future__ import annotations

import json
import os
import time
import tracemalloc
from pathlib import Path

import pytest

from validate_skills import validate_root


@pytest.mark.skipif(os.environ.get("OMNIEDIT_RUN_SKILL_VALIDATOR_BENCHMARK") != "1",
                    reason="run explicitly in CI to report 5k-skill validator metrics")
def test_5000_skill_validator_timing_and_memory(tmp_path):
    entries = []
    for i in range(5_000):
        name = f"synthetic-skill-{i:05d}"
        package = f"synthetic_skill_{i:05d}"
        directory = tmp_path / "video-editing" / name
        (directory / "tests").mkdir(parents=True)
        (directory / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Synthetic skill for validator scale measurement.\n---\n"
            f"# {name}\n\nPackage: {package}\n",
            encoding="utf-8",
        )
        (directory / "tests" / "test_synthetic.py").write_text("def test_placeholder():\n    assert True\n", encoding="utf-8")
        (directory / "pyproject.toml").write_text(
            f'[project]\nname = "{name}"\n[tool.setuptools.packages.find]\ninclude = ["{package}*"]\n',
            encoding="utf-8",
        )
        (directory / "README.md").write_text(f"# {name}\n\nImport package: {package}\n", encoding="utf-8")
        entries.append({"name": name, "path": f"video-editing/{name}",
                        "distribution": name, "package": package})
    (tmp_path / "skill-catalog.json").write_text(
        json.dumps({"schema_version": 1, "skills": entries}), encoding="utf-8"
    )

    tracemalloc.start()
    started = time.perf_counter()
    result = validate_root(tmp_path)
    elapsed = time.perf_counter() - started
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    peak_mib = peak_bytes / (1024 * 1024)
    print("SKILL_VALIDATOR_5K_BENCHMARK " + json.dumps({
        "skills": result["skill_count"], "elapsed_seconds": round(elapsed, 3),
        "peak_tracemalloc_mib": round(peak_mib, 2),
        "json_files": result["json_count"], "test_modules": result["test_count"],
    }, sort_keys=True))
    assert result["passed"], result["errors"][:10]
    assert result["skill_count"] == 5_000
    assert result["test_count"] == 5_000
    assert elapsed < 15.0
    assert peak_mib < 256.0
