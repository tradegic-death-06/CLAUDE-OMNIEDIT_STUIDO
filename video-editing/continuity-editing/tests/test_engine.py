import copy

import pytest

from continuity_editing import analyze, analyze_transition, markdown_report
from continuity_editing.engine import VERDICT_ORDER
from continuity_editing.profiles import default_profile
from conftest import FRAME, request, shot

P = default_profile()


def cut(a, b, intent="dialogue", profile=P):
    for item in (a, b):
        item.setdefault("annotation_confidence", 1.0)
        item.setdefault("scene_id", "s")
        item.setdefault("duration", item["end"] - item["start"])
    return analyze_transition(a, b, FRAME, intent, profile)


def full(a_fields=None, b_fields=None):
    common = {"axis_side": "A", "subject_id": "m", "lighting": {"color_temp_k": 5600, "exposure_ev": 0.0},
              "sound": {"room_tone_db": -50, "ambience_id": "room"}, "time_of_day": "noon",
              "shot_size": "wide", "camera_angle_deg": 0, "annotation_confidence": 1.0}
    a = {"id": "a", "start": 0, "end": 4, "scene_id": "s", **common, **(a_fields or {})}
    b = {"id": "b", "start": 4, "end": 8, "scene_id": "s", **common, **(b_fields or {}),
         "shot_size": "medium", "camera_angle_deg": 40}
    return a, b


def test_matching_cut_is_clean_with_no_treatments():
    t = cut(*full())
    assert t["verdict"] == "clean" and t["risk"] == 0.0 and t["treatments"] == []


def test_scene_change_is_not_scored():
    a, b = full(b_fields={"scene_id": "other", "axis_side": "B"})
    t = cut(a, b)
    assert t["verdict"] == "scene_change" and t["risk"] == 0.0 and t["treatments"] == []
    assert all(v is None for v in t["components"].values())


def test_axis_crossing_with_reversal_is_rejected_and_lists_neutral_shot_first():
    a, b = full({"screen_direction": {"tail": "left"}}, {"axis_side": "B", "screen_direction": {"head": "right"}})
    t = cut(a, b)
    assert t["verdict"] == "reject" and t["risk"] >= 75
    assert any("Hard failure" in r for r in t["reasons"])
    assert t["treatments"][0]["type"] == "insert_neutral_shot"
    assert t["treatments"][0]["parameters"]["duration_s"] == 1.5
    assert [f["priority"] for f in t["treatments"]] == list(range(1, len(t["treatments"]) + 1))


def test_neutral_shot_cover_removes_the_failure():
    a, b = full({"screen_direction": {"tail": "left"}}, {"axis_side": "B", "screen_direction": {"head": "right"}, "covers": ["neutral_shot"]})
    t = cut(a, b)
    assert t["verdict"] == "clean" and t["adjusted_components"]["axis"] == pytest.approx(0.1)
    assert t["components"]["axis"] == 1.0


def test_cutaway_cover_is_weaker_than_neutral_shot():
    a, b = full({}, {"axis_side": "B", "covers": ["cutaway"]})
    assert cut(a, b)["adjusted_components"]["axis"] == pytest.approx(0.3)


def test_single_serious_component_forces_needs_treatment_despite_low_average():
    a, b = full({"eyeline": {"direction": "left"}}, {"reverse_shot": True, "eyeline": {"direction": "left"}})
    t = cut(a, b)
    assert t["verdict"] == "needs_treatment" and t["risk"] >= 45
    assert any("eyeline" in r for r in t["reasons"])
    assert t["treatments"][0]["type"] == "mirror_incoming_shot"


def test_eyeline_height_mismatch_gets_a_vertical_nudge():
    a, b = full({"eyeline": {"direction": "left", "elevation_deg": 10}},
                {"reverse_shot": True, "eyeline": {"direction": "right", "elevation_deg": -15}})
    fix = [f for f in cut(a, b)["treatments"] if f["type"] == "reframe_vertical"]
    assert fix and fix[0]["parameters"]["shift_y_pct"] == 6.0


def test_skipped_action_converts_phase_to_seconds():
    a, b = full({"action": {"id": "pour", "phase_start": 0.0, "phase_end": 0.2, "duration_s": 10}},
                {"action": {"id": "pour", "phase_start": 0.6, "phase_end": 0.9, "duration_s": 10}})
    t = cut(a, b)
    fix = t["treatments"][0]
    assert t["verdict"] == "needs_treatment" and fix["type"] == "restore_skipped_action"
    assert fix["parameters"]["move_in_point_earlier_s"] == 4.0


def test_repeated_action_is_trimmed():
    a, b = full({"action": {"id": "pour", "phase_start": 0.0, "phase_end": 0.6, "duration_s": 10}},
                {"action": {"id": "pour", "phase_start": 0.3, "phase_end": 0.9, "duration_s": 10}})
    fix = cut(a, b)["treatments"][0]
    assert fix["type"] == "trim_repeated_action" and fix["parameters"]["trim_head_s"] == 3.0


def test_lighting_fix_only_lists_cues_beyond_tolerance():
    a, b = full({}, {"lighting": {"color_temp_k": 4200, "exposure_ev": 0.1}})
    fix = [f for f in cut(a, b)["treatments"] if f["type"] == "match_grade"][0]
    assert fix["parameters"] == {"shot": "b", "temperature_shift_k": 1400.0}


def test_sound_bridge_uses_long_crossfade_for_ambience_change():
    a, b = full({}, {"sound": {"room_tone_db": -50, "ambience_id": "street"}})
    fix = [f for f in cut(a, b)["treatments"] if f["type"] == "bridge_sound"][0]
    assert fix["parameters"]["crossfade_ms"] == 400 and fix["parameters"]["lay_ambience"] == "room"
    a, b = full({}, {"sound": {"room_tone_db": -45, "ambience_id": "room"}, "covers": ["sound_bridge"]})
    assert cut(a, b)["adjusted_components"]["sound"] == pytest.approx(0.3 * 0.375, abs=1e-3)


def test_critical_prop_change_triggers_alternate_take():
    a, b = full({"props": {"note": "folded"}, "critical_props": ["note"]}, {"props": {"note": "open"}})
    t = cut(a, b)
    assert t["verdict"] == "needs_treatment"
    assert t["treatments"][0]["type"] == "use_alternate_take"
    assert t["treatments"][0]["parameters"]["items"] == ["note"]


def test_time_transition_cover_relieves_time_of_day_and_action():
    a, b = full({"time_of_day": "dawn"}, {"time_of_day": "dusk", "covers": ["time_transition"]})
    assert cut(a, b)["adjusted_components"]["time_of_day"] == pytest.approx(0.1)


def test_missing_data_is_dropped_not_zeroed_and_lowers_confidence():
    a, b = shot("a", 0, 4), shot("b", 4, 8)
    t = cut(a, b)
    assert t["verdict"] == "insufficient_annotation" and t["confidence"] == 0.0
    assert t["treatments"] == [] and all(v is None for v in t["components"].values())


def test_annotation_confidence_scales_confidence():
    a, b = full({"annotation_confidence": 0.5})
    assert cut(a, b)["confidence"] == pytest.approx(0.5 * cut(*full())["confidence"])


def test_diagnostics_for_gap_unknown_axis_and_missing_eyeline():
    a, b = shot("a", 0, 4), shot("b", 5, 8, reverse_shot=True)
    codes = {d["code"] for d in cut(a, b)["diagnostics"]}
    assert {"not_adjacent", "axis_unknown", "eyeline_unknown"} <= codes


def test_unneeded_cover_is_reported():
    a, b = full({}, {"covers": ["neutral_shot"]})
    assert "cover_not_needed" in {d["code"] for d in cut(a, b)["diagnostics"]}


def test_intent_reweights_components():
    a, b = full({"action": {"id": "x", "phase_start": 0, "phase_end": 0.2}},
                {"action": {"id": "x", "phase_start": 0.35, "phase_end": 0.9}})
    assert cut(a, b, "action")["risk"] > cut(a, b, "dialogue")["risk"] > cut(a, b, "montage")["risk"]


def test_report_summary_scenes_and_markdown():
    s1 = shot("k1", 0, 4, shot_size="close", axis_side="A")
    s2 = shot("k2", 4, 8, shot_size="close", axis_side="B", screen_direction={"head": "right"})
    s1["screen_direction"] = {"tail": "left"}
    s3 = shot("n1", 8, 10, scene_id="other")
    report = analyze(request(s1, s2, s3))
    assert report["summary"]["verdict_counts"] == {"scene_change": 1, "reject": 1}
    assert report["summary"]["scored_cuts"] == 1
    assert report["summary"]["components_at_fault"] == {"axis": 1, "screen_direction": 1}
    assert report["summary"]["highest_risk"][0]["cut"] == "k1->k2"
    text = markdown_report(report)
    assert text.startswith("# Continuity analysis") and "Fix 1 `insert_neutral_shot`" in text
    assert set(report["summary"]["verdict_counts"]) <= set(VERDICT_ORDER)


def test_all_scene_changes_warns():
    report = analyze(request(shot("a", 0, 2, scene_id="x"), shot("b", 2, 4, scene_id="y")))
    assert report["summary"]["mean_risk"] == 0.0
    assert any("scene change" in w for w in report["warnings"])


def test_analysis_does_not_mutate_input():
    data = request(*full())
    before = copy.deepcopy(data)
    analyze(data)
    assert data == before
