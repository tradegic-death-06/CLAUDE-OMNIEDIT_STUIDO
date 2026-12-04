from __future__ import annotations

import copy
import json

import pytest

from omniedit_brain.planning import EditorialPlanError, compile_plan


PLAN = {
    "project": {"title": "Evidence-led short", "brief": "Establish place, then introduce testimony"},
    "frame_rate": 25,
    "sources": [
        {"id": "S1", "uri": "media/location.mp4", "duration_seconds": 30},
        {"id": "S2", "uri": "media/interview.mp4", "duration_seconds": 120},
    ],
    "clips": [
        {"id": "V1", "source_id": "S1", "source_in_seconds": 2, "source_out_seconds": 6,
         "timeline_start_seconds": 0, "track": "V1", "media_kind": "video",
         "role": "establishing", "editorial_intent": "Orient the viewer",
         "rationale": "The brief requests geographic context", "evidence_refs": ["scene:001"]},
        {"id": "V2", "source_id": "S2", "source_in_seconds": 20, "source_out_seconds": 28,
         "timeline_start_seconds": 4, "track": "V1", "media_kind": "video",
         "role": "interview", "editorial_intent": "Introduce the central question",
         "rationale": "The supplied transcript identifies the first complete answer",
         "evidence_refs": ["transcript:line-12"]},
    ],
    "decisions": [{"id": "D1", "statement": "Establishing image precedes testimony"}],
    "assumptions": ["Transcript timestamps are aligned to source S2"],
    "unresolved_questions": ["Confirm location identity before publication"],
    "provenance": {"evidence_pack": "evidence.json", "retrieved_skills": ["story-structure"]},
}


def test_compile_plan_preserves_editorial_decisions_and_provenance():
    edl = compile_plan(PLAN)
    assert edl["schema_version"] == "1.0"
    assert edl["clips"] == PLAN["clips"]
    assert edl["decisions"] == PLAN["decisions"]
    assert edl["assumptions"] == PLAN["assumptions"]
    assert edl["unresolved_questions"] == PLAN["unresolved_questions"]
    assert edl["provenance"] == PLAN["provenance"]


def test_compile_plan_rejects_unknown_sources_and_bad_ranges():
    bad = copy.deepcopy(PLAN)
    bad["clips"][0]["source_id"] = "not-in-sources"
    with pytest.raises(EditorialPlanError, match="UNKNOWN_SOURCE"):
        compile_plan(bad)
    bad = copy.deepcopy(PLAN)
    bad["clips"][0]["source_out_seconds"] = 1
    with pytest.raises(EditorialPlanError, match="NON_POSITIVE_SOURCE_RANGE"):
        compile_plan(bad)


def test_compile_plan_requires_core_fields_and_object():
    with pytest.raises(EditorialPlanError, match="JSON object"):
        compile_plan([])
    with pytest.raises(EditorialPlanError, match="missing required"):
        compile_plan({"project": {"title": "Missing clips"}})


def test_compile_plan_does_not_promote_unknown_fields_to_edl():
    plan = copy.deepcopy(PLAN)
    plan["render_command"] = "should never be copied"
    edl = compile_plan(plan)
    assert "render_command" not in edl


def test_planning_cli_writes_validated_edl(tmp_path):
    from omniedit_brain.planning_cli import main
    source = tmp_path / "plan.json"
    target = tmp_path / "out" / "assembly.edl.json"
    source.write_text(json.dumps(PLAN), encoding="utf-8")
    assert main([str(source), "--output", str(target)]) == 0
    result = json.loads(target.read_text(encoding="utf-8"))
    assert result["schema_version"] == "1.0"
    assert len(result["clips"]) == 2
