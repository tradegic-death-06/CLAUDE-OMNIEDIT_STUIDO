from __future__ import annotations

import json
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lint_skill_quality import (
    SECTION_SPECIFIC_MINIMUMS, SECTION_SPECIFICITY_HEADINGS,
    lint_repository, _package_identifiers, _section_specifics,
)
from new_skill import create_skill, run_skill_tests, scaffold_gate


def write_repo(root: Path, docs: dict[str, str]) -> None:
    skills = []
    for name, content in docs.items():
        folder = root / "video-editing" / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(content, encoding="utf-8")
        package = name.replace("-", "_")
        package_dir = folder / package
        package_dir.mkdir()
        (package_dir / "__init__.py").write_text(
            f"MAX_GAP_FRAMES = 2\n\ndef analyze_{package}(payload):\n    return payload\n",
            encoding="utf-8",
        )
        schemas = folder / "schemas"
        schemas.mkdir()
        (schemas / "input.schema.json").write_text(json.dumps({
            "type": "object", "properties": {
                "source_id": {"type": "string"}, "source_in": {"type": "number"},
                "source_out": {"type": "number"}, "frame_rate": {"type": "number"},
            }
        }), encoding="utf-8")
        skills.append({"name": name, "path": f"video-editing/{name}",
                       "distribution": name, "package": package})
    (root / "skill-catalog.json").write_text(
        json.dumps({"schema_version": 1, "skills": skills}), encoding="utf-8"
    )


def complete_skill(name: str, description: str, unique_topic: str) -> str:
    return (
        f"---\nname: {name}\ndescription: {description}\n---\n\n"
        f"# {name.replace('-', ' ').title()}\n\n"
        f"## Purpose\n\nThe {unique_topic} method evaluates source annotations, "
        "editorial intent, confidence, and evidence provenance. A J-cut can bridge "
        "dialogue across a picture edit; assess its audio lead at 25 fps and record "
        "the source timecode. Preserve uncertainty rather than inventing missing facts.\n\n"
        f"## Workflow\n\nBegin with the incoming and outgoing shot identifiers, then "
        "compare movement direction and the action phase. Record a tolerance of 0.15 s "
        "for synchronization review, inspect the waveform, and explain each proposed "
        "boundary before the editor accepts it.\n\n"
        f"## Input contract\n\nAccept a JSON object with source_id, source_in, "
        "source_out, frame_rate, and evidence references. Validate that 25 fps is "
        "positive, time ranges are ordered, identifiers resolve, and missing values "
        "remain explicitly unknown instead of being silently defaulted.\n\n"
        f"## Executable implementation\n\nUse Python to parse the JSON mapping, "
        "validate the declared fields, and return a structured report. The example "
        f"function analyze_{name.replace('-', '_')}(payload) checks required keys; "
        "the MAX_GAP_FRAMES constant defines the bounded comparison threshold. "
        "The implementation must not alter source media or invent annotations.\n\n"
        f"## Editorial review and safeguards\n\nCompare the picture boundary with "
        "the audio bridge and assess whether an L-cut preserves the speaker's intent. "
        "Check the 0.15 s tolerance, note any contradictory evidence, and require a "
        "human editor to approve changes that affect meaning or continuity. "
        "Reject if the declared frame rate conflicts with the source metadata.\n\n"
        f"## Limitations\n\nThe method cannot infer intent from missing annotations "
        "or certify aesthetic quality. A technically valid EDL can still be editorially "
        "wrong; review the full sequence and retain the original media. "
        "For each source record, preserve reel identifier, acquisition date, rights "
        "status, and provenance checksum; reject a mismatched frame-rate declaration "
        "before generating a reuse recommendation.\n"
    )

def test_deliberately_generic_skill_fails_specificity_structure_and_depth(tmp_path):
    generic = (
        "---\nname: generic-editing\ndescription: A general skill for video editing.\n---\n"
        "# Generic Editing\n\n## Purpose\n\nHelps edit videos.\n"
    )
    write_repo(tmp_path, {"generic-editing": generic})
    result = lint_repository(tmp_path)
    assert not result["passed"]
    assert any("description needs" in error for error in result["errors"])
    assert any("required section missing" in error for error in result["errors"])
    assert any("too shallow" in error for error in result["errors"])
    with pytest.raises(RuntimeError, match="quality-lint errors"):
        create_skill(
            "second-skill", root=tmp_path,
            test_runner=lambda skill_dir, root: (True, "should not run"),
        )
    assert not (tmp_path / "video-editing" / "second-skill").exists()


def test_near_duplicate_skill_is_rejected_and_nearest_is_reported(tmp_path):
    first = complete_skill(
        "motion-continuity",
        "Analyze annotated movement phases and compare subject position, direction, velocity, and action timing across adjacent shots.",
        "motion continuity",
    )
    duplicate = first.replace("motion-continuity", "movement-continuity").replace(
        "Analyze annotated movement phases and compare subject position, direction, velocity, and action timing across adjacent shots.",
        "Evaluate annotated movement phases and compare subject position, direction, velocity, and action timing across adjacent shots.",
    )
    write_repo(tmp_path, {"motion-continuity": first, "movement-continuity": duplicate})
    result = lint_repository(tmp_path)
    assert not result["passed"]
    assert any("too similar to" in error for error in result["errors"])
    assert result["nearest"]["movement-continuity"]["name"] == "motion-continuity"
    assert result["nearest"]["movement-continuity"]["body_score"] > 0.7


def test_good_distinct_skill_passes_quality_lint(tmp_path):
    good = complete_skill(
        "archive-provenance",
        "Audit archive-footage provenance, source dates, rights metadata, attribution, and evidentiary confidence before editorial reuse.",
        "archive provenance",
    )
    write_repo(tmp_path, {"archive-provenance": good})
    result = lint_repository(tmp_path)
    assert result["passed"], result["errors"]
    assert result["skill_count"] == 1


def test_padded_repeated_sentence_fails_within_each_section(tmp_path):
    description = (
        "Analyze annotated source continuity, shot timing, movement phases, "
        "editorial transitions, and evidence provenance for a defined workflow."
    )
    sentence = (
        "This workflow provides useful guidance for the editing process and "
        "explains how the user can complete each project with careful review."
    )
    sections = (
        "Purpose", "Workflow", "Input contract", "Executable implementation",
        "Editorial review and safeguards", "Limitations",
    )
    content = (
        f"---\nname: padded-filler\ndescription: {description}\n---\n\n"
        "# Padded Filler\n\n"
        + "".join(f"## {heading}\n\n" + (sentence + " ") * 7 + "\n\n"
                  for heading in sections)
    )
    write_repo(tmp_path, {"padded-filler": content})
    result = lint_repository(tmp_path)
    assert not result["passed"]
    assert any(
        "repeated sentence" in error or "low lexical diversity" in error
        for error in result["errors"]
    )


def test_todo_and_boilerplate_markers_are_rejected(tmp_path):
    content = complete_skill(
        "unfinished-skill",
        "Analyze annotated transition intent, shot boundaries, editorial continuity, timing, and review evidence for a defined workflow.",
        "unfinished skill",
    ).replace("The unfinished skill method", "TODO: This skill method")
    write_repo(tmp_path, {"unfinished-skill": content})
    result = lint_repository(tmp_path)
    assert not result["passed"]
    assert any("TODO/placeholder" in error for error in result["errors"])



def test_scaffold_refuses_next_skill_when_previous_skill_tests_fail(tmp_path):
    existing = complete_skill(
        "existing-skill",
        "Analyze annotated source continuity, movement phase, timing offsets, and evidence quality for adjacent editorial shots.",
        "existing skill",
    )
    write_repo(tmp_path, {"existing-skill": existing})
    test_dir = tmp_path / "video-editing" / "existing-skill" / "tests"
    test_dir.mkdir()
    (test_dir / "test_existing.py").write_text("def test_failure():\n    assert False\n", encoding="utf-8")
    failed_runner = lambda skill_dir, root: (False, "1 failed: test_failure")
    errors = scaffold_gate(tmp_path, test_runner=failed_runner)
    assert any("tests failed" in error for error in errors)
    with pytest.raises(RuntimeError, match="tests failed"):
        create_skill("next-skill", root=tmp_path, test_runner=failed_runner)
    assert not (tmp_path / "video-editing" / "next-skill").exists()


def test_scaffold_gate_runs_tests_after_existing_content_lints_cleanly(tmp_path):
    existing = complete_skill(
        "existing-skill",
        "Analyze annotated source continuity, movement phase, timing offsets, and evidence quality for adjacent editorial shots.",
        "existing skill",
    )
    write_repo(tmp_path, {"existing-skill": existing})
    calls = []
    def passing_runner(skill_dir, root):
        calls.append(skill_dir.name)
        return True, "2 passed"
    assert scaffold_gate(tmp_path, test_runner=passing_runner) == []
    assert calls == ["existing-skill"]



def test_real_scaffold_test_runner_executes_skill_pytest_suite(tmp_path):
    skill_dir = tmp_path / "video-editing" / "runner-check"
    test_dir = skill_dir / "tests"
    test_dir.mkdir(parents=True)
    (test_dir / "test_runner.py").write_text(
        "def test_runner_executes_this_suite():\n    assert 2 + 2 == 4\n",
        encoding="utf-8",
    )
    passed, output = run_skill_tests(skill_dir, tmp_path)
    assert passed, output
    assert "1 passed" in output


def test_many_unique_generic_sentences_fail_generic_phrase_ratio(tmp_path):
    fixture = Path(__file__).parent / "tests" / "fixtures" / "padded-generic.md"
    content = fixture.read_text(encoding="utf-8")
    write_repo(tmp_path, {"padded-generic": content})
    result = lint_repository(tmp_path)
    assert not result["passed"]
    assert any("generic-phrase ratio" in error and "Purpose" in error
               for error in result["errors"])
    assert any("concrete specifics measured" in error for error in result["errors"])


def test_short_concrete_skill_passes_with_package_identifiers(tmp_path):
    fixture = Path(__file__).parent / "tests" / "fixtures" / "short-concrete.md"
    content = fixture.read_text(encoding="utf-8")
    write_repo(tmp_path, {"short-concrete": content})
    package = tmp_path / "video-editing" / "short-concrete" / "short_concrete"
    package.joinpath("__init__.py").write_text(
        "MAX_GAP_FRAMES = 2\n\ndef analyze_jump_cut(payload):\n    return payload\n",
        encoding="utf-8",
    )
    schema = tmp_path / "video-editing" / "short-concrete" / "schemas" / "input.schema.json"
    schema.write_text(json.dumps({
        "type": "object", "properties": {
            "source_id": {"type": "string"}, "source_in": {"type": "number"},
            "source_out": {"type": "number"}, "frame_rate": {"type": "number"},
            "max_gap_frames": {"type": "integer"},
        }
    }), encoding="utf-8")
    result = lint_repository(tmp_path)
    assert result["passed"], result["errors"]


def test_every_real_catalog_skill_passes_quality_lint_under_two_seconds():
    import time
    from lint_skill_quality import ROOT

    started = time.perf_counter()
    result = lint_repository(ROOT)
    elapsed = time.perf_counter() - started
    assert result["passed"], result["errors"]
    # The catalog grows by one skill at a time; only guard against it shrinking.
    assert result["skill_count"] >= 9
    assert elapsed < 2.0, f"catalog lint took {elapsed:.3f}s (maximum 2.000s)"



def test_package_specificity_recognizes_functions_fields_files_and_cli_options(tmp_path):
    package = tmp_path / "video-editing" / "jump-cut"
    scripts = package / "scripts"
    schemas = package / "schemas"
    scripts.mkdir(parents=True)
    schemas.mkdir()
    skill_doc = package / "SKILL.md"
    skill_doc.write_text("# Test skill\n", encoding="utf-8")
    (scripts / "jump_cut.py").write_text(
        "def analyze_jump_cut(payload):\n"
        "    return payload\n"
        "parser.add_argument('--max-gap-frames')\n",
        encoding="utf-8",
    )
    (schemas / "input.schema.json").write_text(json.dumps({
        "type": "object",
        "properties": {"source_id": {"type": "string"}},
    }), encoding="utf-8")
    identifiers = _package_identifiers(skill_doc)
    references = (
        "Call analyze_jump_cut with source_id. See scripts/jump_cut.py "
        "and pass --max-gap-frames."
    )
    numbers, found_identifiers, failures = _section_specifics(references, identifiers)
    assert numbers == 0
    assert found_identifiers >= 4
    assert failures == 0


def test_each_required_section_type_has_a_positive_specificity_minimum():
    assert set(SECTION_SPECIFIC_MINIMUMS) == set(SECTION_SPECIFICITY_HEADINGS)
    assert all(minimum >= 1 for minimum in SECTION_SPECIFIC_MINIMUMS.values())
