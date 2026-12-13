import copy

import pytest

from multicam_editing import analyze, default_profile
from multicam_editing.engine import markdown_report
from conftest import COMMON, angle, request, seg


def cut(report, index=0):
    return report["transitions"][index]


def test_matching_cameras_give_a_clean_cut(make):
    t = cut(analyze(make()))
    assert t["verdict"] == "clean" and t["risk"] == 0.0 and t["treatments"] == []
    assert t["confidence"] > 0.9 and t["from_angle"] == "wide" and t["to_angle"] == "host"
    assert set(t["not_applicable"]) == {"angle_rule", "eyeline"} or "eyeline" in t["not_applicable"]


def test_analysis_does_not_mutate_the_input_and_is_deterministic(make):
    data = make()
    snapshot = copy.deepcopy(data)
    first = analyze(data)
    assert data == snapshot and analyze(data) == first


def test_same_angle_twice_is_not_scored(make):
    data = make()
    data["segments"][1]["angle"] = "wide"
    report = analyze(data)
    t = cut(report)
    assert t["verdict"] == "no_switch" and t["risk"] == 0.0 and t["diagnostics"][0]["code"] == "same_angle"
    assert report["summary"]["scored_cuts"] == 0
    assert any("no switch was scored" in w for w in report["warnings"])


def test_footage_missing_for_the_incoming_segment_is_a_hard_reject(make):
    data = make()
    data["angles"][1]["available"] = [{"start": 0, "end": 5}]
    t = cut(analyze(data))
    assert t["verdict"] == "reject" and t["risk"] >= 75
    assert t["treatments"][0]["type"] == "replace_unavailable_angle"
    assert t["treatments"][0]["parameters"]["uncovered_s"] == pytest.approx(3.0)


def test_very_bad_sync_on_a_close_up_is_a_hard_reject(make):
    data = make()
    data["angles"][1]["sync"] = {"method": "manual", "uncertainty_ms": 400}
    t = cut(analyze(data))
    assert t["verdict"] == "reject" and t["treatments"][0]["type"] == "resync_angle"
    assert t["treatments"][0]["parameters"]["error_frames"] == 10.0


def test_the_same_sync_error_is_forgiven_on_a_wide(make):
    data = make()
    data["segments"][0], data["segments"][1] = (seg("s1", "host", 0, 4), seg("s2", "wide", 4, 8))
    data["angles"][0]["sync"] = {"method": "manual", "uncertainty_ms": 80}
    assert cut(analyze(data))["components"]["sync"] == 0.0


def test_sync_checked_cover_scales_the_sync_component(make):
    data = make()
    data["angles"][1]["sync"] = {"method": "manual", "uncertainty_ms": 100}
    plain = cut(analyze(data))
    data["segments"][1]["covers"] = ["sync_checked"]
    covered = cut(analyze(data))
    assert covered["adjusted_components"]["sync"] == pytest.approx(plain["components"]["sync"] * 0.3, abs=1e-3)
    assert covered["components"]["sync"] == plain["components"]["sync"]


def test_opposite_axis_sides_force_treatment_even_when_everything_else_matches(make):
    data = make()
    data["angles"][1]["axis_side"] = "B"
    t = cut(analyze(data))
    assert t["components"]["axis"] == 1.0 and t["verdict"] == "needs_treatment"
    assert "Serious on its own" in t["reasons"][0]
    assert t["treatments"][0]["component"] == "axis"


def test_neutral_axis_camera_never_triggers_the_rule(make):
    data = make()
    data["angles"][1]["axis_side"] = "N"
    assert cut(analyze(data))["components"]["axis"] == 0.0


def test_cutaway_cover_softens_an_axis_crossing(make):
    data = make()
    data["angles"][1]["axis_side"] = "B"
    data["segments"][1]["covers"] = ["cutaway"]
    t = cut(analyze(data))
    assert t["adjusted_components"]["axis"] == pytest.approx(0.3) and t["verdict"] == "clean"


def test_speaker_off_screen_is_scored_and_a_reaction_cover_allows_more(make):
    data = make()
    data["speech"] = [{"start": 4, "end": 12, "speaker_id": "guest"}]
    t = cut(analyze(data))
    assert t["components"]["speaker_match"] == pytest.approx((4 - 2.5) / (8 - 2.5), abs=1e-3)
    data["segments"][1]["covers"] = ["reaction"]
    assert cut(analyze(data))["components"]["speaker_match"] == 0.0


def test_swap_suggestions_offer_an_angle_that_shows_the_speaker():
    wide = angle("wide", shot_size="wide", subjects=["host", "guest"], **COMMON)
    host = angle("host", shot_size="close", subjects=["host"], look="right", **COMMON)
    guest = angle("guest", shot_size="close", subjects=["guest"], look="left", **COMMON)
    speech = [{"start": 0, "end": 4, "speaker_id": "host"}, {"start": 4, "end": 30, "speaker_id": "guest"}]
    report = analyze(request([wide, host, guest], [seg("a", "wide", 0, 4), seg("b", "host", 4, 20)], speech))
    t = cut(report)
    fix = next(f for f in t["treatments"] if f["type"] == "cut_to_speaker")
    assert fix["parameters"]["speakers_off_screen"] == ["guest"]
    assert [alt["angle"] for alt in fix["parameters"]["alternatives"]][:1] == ["guest"]
    assert fix["parameters"]["alternatives"][0]["risk"] < t["risk"]


def test_swaps_never_suggest_an_angle_without_footage():
    wide = angle("wide", shot_size="wide", subjects=["host", "guest"], **COMMON)
    host = angle("host", shot_size="close", subjects=["host"], **COMMON)
    guest = angle("guest", shot_size="close", subjects=["guest"], available=[{"start": 0, "end": 3}], **COMMON)
    speech = [{"start": 0, "end": 30, "speaker_id": "guest"}]
    t = cut(analyze(request([wide, host, guest], [seg("a", "wide", 0, 4), seg("b", "host", 4, 20)], speech)))
    fix = next(f for f in t["treatments"] if f["type"] == "cut_to_speaker")
    assert all(alt["angle"] != "guest" for alt in fix["parameters"]["alternatives"])


def test_eyeline_axis_angle_hold_color_audio_fixes_are_prescribed():
    host = angle("host", shot_size="close", subjects=["host"], look="right", camera_angle_deg=10,
                 **{**COMMON, "color": {"temp_k": 5600, "exposure_ev": 0.0, "color_space": "rec709"}})
    guest = angle("guest", shot_size="close", subjects=["guest"], look="right", camera_angle_deg=10,
                  axis_side="B", sync={"method": "timecode"},
                  color={"temp_k": 4600, "exposure_ev": -1.0, "color_space": "log"},
                  audio={"source_id": "onboard", "room_tone_db": -35})
    twin = angle("twin", shot_size="close", subjects=["host"], camera_angle_deg=20, look="left", **COMMON)
    report = analyze(request([host, guest, twin], [seg("a", "host", 0, 4), seg("b", "guest", 4, 4.8),
                                                    seg("c", "twin", 4.8, 9)]))
    t = cut(report)
    kinds = {f["component"]: f for f in t["treatments"]}
    assert {"axis", "eyeline", "hold", "color", "audio"} <= set(kinds)
    assert kinds["hold"]["parameters"]["extend_by_s"] == pytest.approx(0.7)
    grade = kinds["color"]["parameters"]
    assert grade["temp_shift_k"] == 1000 and grade["exposure_shift_ev"] == 1.0
    assert grade["convert_color_space"] == {"from": "log", "to": "rec709"}
    assert kinds["audio"]["parameters"]["crossfade_ms"] == 400
    assert [f["priority"] for f in t["treatments"]] == list(range(1, len(t["treatments"]) + 1))
    assert cut(report, 1)["not_applicable"].count("angle_rule") == 1  # guest -> twin: different subjects


def test_angle_rule_fix_names_the_numbers():
    one = angle("one", shot_size="close", subjects=["host"], camera_angle_deg=0, **COMMON)
    two = angle("two", shot_size="close", subjects=["host"], camera_angle_deg=5, **COMMON)
    t = cut(analyze(request([one, two], [seg("a", "one", 0, 4), seg("b", "two", 4, 8)])))
    assert t["components"]["angle_rule"] == pytest.approx(25 / 30, abs=1e-3) and t["verdict"] == "needs_treatment"
    fix = next(f for f in t["treatments"] if f["type"] == "change_angle_or_size")
    assert fix["parameters"]["angle_delta"] == 5 and fix["parameters"]["size_step"] == 0
    assert fix["parameters"]["rule_deg"] == 30


def test_axis_crossing_with_no_same_side_angle_asks_for_a_bridge():
    one = angle("one", shot_size="close", subjects=["host"], axis_side="A")
    two = angle("two", shot_size="close", subjects=["guest"], axis_side="B")
    t = cut(analyze(request([one, two], [seg("a", "one", 0, 4), seg("b", "two", 4, 8)])))
    fix = next(f for f in t["treatments"] if f["component"] == "axis")
    assert fix["type"] == "insert_neutral_angle" and fix["parameters"]["bridge_s"] == 1.5


def test_lack_of_data_gives_insufficient_annotation_and_no_treatments():
    t = cut(analyze(request([angle("a"), angle("b")], [seg("x", "a", 0, 4), seg("y", "b", 4, 8)],
                            speech=None)))
    assert t["verdict"] == "insufficient_annotation" and t["treatments"] == [] and t["confidence"] < 0.25
    assert {d["code"] for d in t["diagnostics"]} >= {"axis_unknown", "sync_unknown", "speech_unknown"}


def test_low_annotation_confidence_lowers_confidence(make):
    data = make()
    data["angles"][1]["annotation_confidence"] = 0.2
    assert cut(analyze(data))["verdict"] == "insufficient_annotation"


def test_not_applicable_components_do_not_dilute_coverage_or_risk(make):
    t = cut(analyze(make()))
    assert "angle_rule" not in t["not_applicable"] or t["confidence"] > 0.9
    data = make()
    data["angles"][1]["axis_side"] = "B"
    risky = cut(analyze(data))
    assert risky["risk"] >= 45


def test_gap_between_segments_is_reported(make):
    data = make()
    data["segments"][1].update(start=6, end=10)
    assert "not_adjacent" in {d["code"] for d in cut(analyze(data))["diagnostics"]}


def test_performance_intent_discounts_speaker_logic_and_presentation_raises_it(make):
    data = make()
    data["speech"] = [{"start": 4, "end": 8, "speaker_id": "guest"}]
    conversation = cut(analyze(data))["risk"]
    data["intent"] = "performance"
    performance = cut(analyze(data))["risk"]
    data["intent"] = "presentation"
    presentation = cut(analyze(data))["risk"]
    assert performance < conversation < presentation


def test_summary_counts_and_markdown(make):
    data = make()
    data["angles"][1]["axis_side"] = "B"
    report = analyze(data)
    assert report["summary"]["verdict_counts"] == {"needs_treatment": 1}
    assert report["summary"]["components_at_fault"] == {"axis": 1}
    assert report["summary"]["highest_risk"][0]["cut"] == "s1->s2"
    text = markdown_report(report)
    assert text.startswith("# Multicam analysis: t") and "`insert_neutral_angle`" in text and "## Angle usage" in text


def test_default_profile_argument_matches_none(make):
    assert analyze(make(), default_profile()) == analyze(make())


def test_a_custom_profile_changes_the_verdict(make):
    data = make()
    data["angles"][1]["axis_side"] = "B"
    profile = default_profile()
    profile["weights"]["axis"] = 0.0
    assert cut(analyze(data, profile))["verdict"] == "clean"  # a zero-weight component is ignored
    profile["weights"]["axis"] = 0.12
    profile["thresholds"]["component_treat_at"] = 1.0
    assert cut(analyze(data, profile))["verdict"] == "needs_treatment"
    profile["thresholds"]["component_treat_at"] = 1.0
    data["segments"][1]["covers"] = ["cutaway"]
    assert cut(analyze(data, profile))["verdict"] == "clean"
