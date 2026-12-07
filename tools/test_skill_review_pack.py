from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill_review_pack import build_review_pack


def skill_doc(name: str, topic: str) -> str:
    return (
        f"---\nname: {name}\ndescription: Analyze {topic} annotations, timing, "
        "editorial intent, confidence, and evidence provenance for a defined workflow.\n---\n\n"
        f"# {name}\n\n"
        f"## Purpose\n\nThe {topic} method evaluates source annotations, editorial "
        "intent, confidence, and evidence provenance. A J-cut bridges dialogue across "
        "a picture edit; assess its audio lead at 25 fps and record source timecode. "
        "Preserve uncertainty rather than inventing missing facts.\n\n"
        f"## Workflow\n\nBegin with incoming and outgoing shot identifiers, then "
        "compare movement direction and action phase. Record a tolerance of 0.15 s for "
        "synchronization review, inspect the waveform, and explain each proposed boundary "
        "before the editor accepts it.\n\n"
        f"## Input contract\n\nAccept a JSON object with source_id, source_in, "
        "source_out, frame_rate, and evidence references. Validate that 25 fps is "
        "positive, time ranges are ordered, identifiers resolve, and missing values "
        "remain explicitly unknown instead of being silently defaulted.\n\n"
        f"## Executable implementation\n\nUse Python to parse the JSON mapping, "
        "validate declared fields, and return a structured report. The analyze_{name.replace('-', '_')} "
        "function checks required keys; MAX_GAP_FRAMES defines the bounded comparison "
        "threshold. The implementation must not alter source media or invent annotations.\n\n"
        f"## Editorial review and safeguards\n\nCompare the picture boundary with "
        "the audio bridge and assess whether an L-cut preserves the speaker's intent. "
        "Check the 0.15 s tolerance, note contradictory evidence, and require a human "
        "editor to approve changes that affect meaning or continuity. Reject if the "
        "declared frame rate conflicts with source metadata.\n\n"
        f"## Limitations\n\nThe method cannot infer intent from missing annotations "
        "or certify aesthetic quality. A technically valid EDL can still be editorially "
        "wrong; review the full sequence and retain original media. Preserve reel "
        "identifier, acquisition date, rights status, and provenance checksum.\n"
    )


def make_repo(root: Path, names=("alpha", "beta", "gamma", "delta")) -> None:
    skills = []
    for name in names:
        folder = root / "video-editing" / name
        package = folder / "sample_package"
        tests = folder / "tests"
        schemas = folder / "schemas"
        package.mkdir(parents=True)
        tests.mkdir()
        schemas.mkdir()
        (schemas / "input.schema.json").write_text(json.dumps({
            "type": "object",
            "properties": {
                "source_id": {"type": "string"},
                "source_in": {"type": "number"},
                "source_out": {"type": "number"},
                "frame_rate": {"type": "number"},
            },
        }), encoding="utf-8")
        (folder / "SKILL.md").write_text(skill_doc(name, name + " continuity"), encoding="utf-8")
        (package / "__init__.py").write_text(
            f'MAX_GAP_FRAMES = 2\n\ndef analyze_{name.replace("-", "_")}(payload):\n'
            '    """Analyze a supplied sample payload."""\n    return payload\n',
            encoding="utf-8",
        )
        (package / "cli.py").write_text(
            'import argparse\nparser = argparse.ArgumentParser()\n'
            'parser.add_argument("--input")\nparser.add_subparsers().add_parser("inspect")\n',
            encoding="utf-8",
        )
        (tests / "test_sample.py").write_text(
            "def test_sample():\n    assert 2 + 2 == 4\n", encoding="utf-8"
        )
        (folder / "pyproject.toml").write_text(
            '[project.scripts]\nsample-cli = "sample_package.cli:main"\n',
            encoding="utf-8",
        )
        skills.append({"name": name, "path": f"video-editing/{name}",
                       "distribution": name, "package": "sample_package"})
    (root / "skill-catalog.json").write_text(
        json.dumps({"schema_version": 1, "skills": skills}), encoding="utf-8"
    )


def passing_tests(skill_dir: Path, root: Path) -> tuple[bool, str]:
    return True, "1 passed in 0.01s"


def test_review_pack_reports_sections_specifics_similarity_api_and_tests(tmp_path):
    make_repo(tmp_path)
    report, passed = build_review_pack(tmp_path, "alpha", test_runner=passing_tests)
    assert passed, report
    assert "Required sections" in report
    assert "| workflow | present | Workflow |" in report
    assert "Concrete specifics by section" in report
    assert "Three most similar skills" in report
    assert "| beta |" in report or "| gamma |" in report
    assert "180-second timeout" in report
    assert "sample_package.analyze_alpha" in report
    assert "Analyze a supplied sample payload." in report
    assert "--input" in report and "inspect" in report and "sample-cli" in report


def test_placeholder_line_number_fails_overall_result(tmp_path):
    make_repo(tmp_path)
    path = tmp_path / "video-editing" / "alpha" / "SKILL.md"
    path.write_text(path.read_text(encoding="utf-8") + "\nTODO: finish this section\n",
                    encoding="utf-8")
    report, passed = build_review_pack(tmp_path, "alpha", test_runner=passing_tests)
    assert not passed
    assert "Line " in report and "TODO: finish this section" in report
    assert "Overall result: FAIL" in report


def test_failed_skill_tests_fail_overall_result(tmp_path):
    make_repo(tmp_path)
    report, passed = build_review_pack(
        tmp_path, "alpha", test_runner=lambda skill_dir, root: (False, "1 failed")
    )
    assert not passed
    assert "**FAIL**" in report
    assert "1 failed" in report


def test_unknown_skill_is_rejected(tmp_path):
    make_repo(tmp_path)
    with pytest.raises(ValueError, match="not found"):
        build_review_pack(tmp_path, "missing", test_runner=passing_tests)
