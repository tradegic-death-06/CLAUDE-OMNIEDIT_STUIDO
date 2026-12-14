import copy

import pytest

from scripts.match_engine import analyze_sequence, compare


def cand(data, profile="balanced", settings=None):
    return analyze_sequence(data, settings, profile)["candidates"][0]


def test_identical_shots_are_a_strong_match(pair):
    c = cand(pair())
    assert c["verdict"] == "strong_match" and c["overall_score"] > 0.95 and c["adjustments"] == []
    assert c["strong_dimensions"] and c["critical_failures"] == []


def test_analysis_is_deterministic_and_does_not_mutate(pair):
    data = pair()
    snap = copy.deepcopy(data)
    assert analyze_sequence(data) == analyze_sequence(data) and data == snap


def test_dimension_scores_are_symmetric(pair):
    data = pair()
    data["shots"][1]["features"].update(center=[0.6, 0.45], scale=0.2, dominant_colours=["#336699"], action_phase=0.7)
    ab = compare(data["shots"][0], data["shots"][1])
    ba = compare(data["shots"][1], data["shots"][0])
    assert {k: v["score"] for k, v in ab.items()} == {k: v["score"] for k, v in ba.items()}


def test_missing_features_lower_confidence_not_score(pair):
    full = cand(pair())
    data = pair()
    for key in ("dominant_colours", "action_phase", "motion_vector"):
        data["shots"][0]["features"].pop(key)
    c = cand(data)
    assert c["confidence"] < full["confidence"] and c["overall_score"] == pytest.approx(full["overall_score"], abs=0.05)
    assert c["dimensions"]["colour"]["status"] == "unknown"


def test_sparse_input_is_insufficient_evidence_not_a_zero_match():
    c = cand({"title": "x", "shots": [{"id": "a"}, {"id": "b"}]})
    assert c["verdict"] == "insufficient_evidence" and c["confidence"] == 0 and c["match_kind"] is None


def test_a_critical_mismatch_cannot_hide_inside_a_high_average(pair):
    data = pair()
    data["shots"][1]["features"]["motion_vector"] = [-1, 0]
    balanced = cand(data)
    strict = cand(data, "strict_continuity")
    assert balanced["verdict"] == "strong_match" or balanced["verdict"] == "workable"
    assert strict["verdict"] == "critical_mismatch" and "direction" in strict["critical_failures"]
    assert any(d["code"] == "CRITICAL_MISMATCH" for d in strict["diagnostics"])
    assert strict["overall_score"] > 0.45  # the average alone would not have flagged it


def test_intentional_contrast_changes_a_weak_verdict_to_contrast_by_design(pair):
    data = pair()
    data["shots"][1].update(intentional_contrast=True)
    data["shots"][1]["features"] = {"shape_tags": ["square"], "center": [0.1, 0.9], "scale": 0.9,
                                    "dominant_colours": ["#FF0000"], "action_phase": 0.0, "motion_vector": [-1, 0],
                                    "subject_ids": ["door"], "framing": "wide"}
    c = cand(data)
    assert c["verdict"] == "contrast_by_design" and any(d["code"] == "INTENTIONAL_CONTRAST" for d in c["diagnostics"])


def test_documented_diagnostics_are_emitted(pair):
    data = pair()
    f = data["shots"][1]["features"]
    f.update(subject_ids=["other"], eyeline_target="x", motion_vector=[-1, 0], action_phase=0.0)
    data["shots"][0]["features"]["eyeline_target"] = "y"
    codes = {d["code"] for d in cand(data)["diagnostics"]}
    assert {"SUBJECT_ID_CHANGE", "EYELINE_TARGET_CHANGE", "DIRECTION_REVERSAL", "ACTION_PHASE_MISMATCH"} <= codes


def test_short_outgoing_shot_is_warned(pair):
    data = pair()
    data["shots"][1]["time_seconds"] = 0.4
    assert any(d["code"] == "SHORT_OUTGOING_SHOT" for d in cand(data)["diagnostics"])
    data["shots"][1]["time_seconds"] = 5
    assert not any(d["code"] == "SHORT_OUTGOING_SHOT" for d in cand(data)["diagnostics"])


def test_reframe_adjustment_gives_numbers(pair):
    data = pair()
    data["shots"][1]["features"].update(center=[0.6, 0.4], scale=0.15)
    c = cand(data)
    reframe = next(a for a in c["adjustments"] if a["type"] == "reframe_incoming")
    assert reframe["parameters"]["position_offset"] == [-0.1, 0.1] and reframe["parameters"]["scale_factor"] == 2.0
    assert "resolution" in reframe["reason"]


def test_other_adjustments(pair):
    data = pair()
    f = data["shots"][1]["features"]
    f.update(dominant_colours=["#00AA00"], motion_vector=[-1, 0], action_phase=0.9)
    kinds = {a["type"] for a in cand(data)["adjustments"]}
    assert {"grade_incoming_toward_outgoing", "flip_incoming_horizontally", "slip_incoming_action_phase"} <= kinds
    slip = next(a for a in cand(data)["adjustments"] if a["type"] == "slip_incoming_action_phase")
    assert slip["parameters"]["phase_delta"] == pytest.approx(0.4)


def test_match_kind_classification(pair):
    data = pair()
    for s in data["shots"]:
        s["features"] = {"shape_tags": ["circle"], "dominant_colours": ["#FFFFFF"]}
    assert cand(data)["match_kind"] == "graphic"
    for s in data["shots"]:
        s["features"] = {"action_phase": 0.5, "motion_vector": [1, 0]}
    assert cand(data)["match_kind"] == "continuity"
    for s in data["shots"]:
        s["features"] = {"semantic_tags": ["time"], "audio_motifs": ["tick"]}
    assert cand(data)["match_kind"] == "conceptual"


def test_summary_counts_and_best_boundary(template):
    r = analyze_sequence(template)
    assert r["candidate_count"] == 2 and r["summary"]["verdict_counts"] == {"contrast_by_design": 1, "strong_match": 1}
    assert r["summary"]["best_boundary"] == "SHOT_A -> SHOT_B" and r["schema_version"] == "2.0"


def test_every_profile_runs_on_the_template(template):
    for name in ("balanced", "strict_continuity", "expressive_match", "audio_led"):
        assert analyze_sequence(template, None, name)["profile"] == name


def test_shared_timeline_input_still_works():
    settings = {"profiles": {"balanced": {"weights": {"graphic": 1}}}}
    r = analyze_sequence({"title": "Shared", "duration": 2, "shots": [
        {"id": "a", "start": 0, "end": 1, "features": {"shape_tags": ["circle"]}},
        {"id": "b", "start": 1, "end": 2, "features": {"shape_tags": ["circle"]}}]}, settings)
    assert r["candidate_count"] == 1 and r["candidates"][0]["dimensions"]["graphic"]["score"] == 1


def test_framing_label_contributes_to_composition(pair):
    data = pair()
    for s in data["shots"]:
        s["features"] = {"framing": "wide"}
    data["shots"][1]["features"]["framing"] = "extreme_close_up"
    assert cand(data)["dimensions"]["composition"]["score"] == 0
