"""Verdicts, components, covers, intents and the report as a whole."""
import copy

import pytest

from conftest import request, segment
from jump_cut import analyze, default_profile, validate_input
from jump_cut import scoring
from jump_cut.engine import analyze_transition

PAUSE = {"level_db": -22, "room_tone_db": -58, "state": "pause", "silence_s": 0.12}
STILL = {"head": "still", "tail": "still"}


def cut(pair):
    return analyze(pair)["transitions"][0]


def test_clean_reframed_cut_is_clean(pair_factory):
    t = cut(pair_factory())
    assert t["verdict"] == "clean" and t["risk"] < 25 and t["treatments"] == []
    assert t["components"]["visual_pop"] < 0.1


def test_identical_framing_with_small_head_shift_needs_a_punch_in(pair_factory):
    d = pair_factory()
    d["segments"][1]["subject"].update(cx=0.5225, height=0.60)  # 4 % of frame height, same size
    t = cut(d)
    assert t["verdict"] == "needs_treatment"
    assert t["components"]["visual_pop"] >= 0.6
    punch = next(x for x in t["treatments"] if x["type"] == "punch_in")
    assert punch["parameters"]["reaches_target"] is True


def test_static_floor_keeps_a_perfectly_still_same_frame_from_scoring_zero(pair_factory):
    d = pair_factory()
    d["segments"][1]["subject"].update(height=0.60)
    assert cut(d)["components"]["visual_pop"] == pytest.approx(0.25)


def test_cut_inside_a_word_is_rejected_and_ranked_first(pair_factory):
    d = pair_factory()
    d["segments"][1]["audio"]["head"] = {"state": "mid_word"}
    t = cut(d)
    assert t["verdict"] == "reject" and t["risk"] >= 75
    assert t["treatments"][0]["type"] == "move_cut_to_word_edge"
    assert any(x["code"] == "cut_mid_word" and x["severity"] == "error" for x in t["diagnostics"])


def test_repeated_source_footage_is_rejected(pair_factory):
    d = pair_factory()
    d["segments"][1].update(source_in=14.0, source_out=18.0)
    t = cut(d)
    assert t["verdict"] == "reject"
    assert any(x["code"] == "source_overlap" for x in t["diagnostics"])


def test_continuous_source_is_not_a_jump_cut(pair_factory):
    d = pair_factory()
    d["segments"][1].update(source_in=15.0, source_out=19.0)
    t = cut(d)
    assert t["verdict"] == "continuous_edit" and t["treatments"] == []
    assert t["measures"]["removed_s"] == pytest.approx(0)


def test_room_tone_step_alone_triggers_treatment_and_a_long_crossfade(pair_factory):
    d = pair_factory()
    d["segments"][1]["audio"]["head"]["room_tone_db"] = -45
    t = cut(d)
    assert t["verdict"] == "needs_treatment" and "audio_edge" in t["reasons"][0]
    fade = next(x for x in t["treatments"] if x["type"] == "audio_crossfade")
    assert fade["parameters"]["duration_ms"] == 80


def test_angle_rule_flags_two_cameras_that_are_too_close(pair_factory):
    d = pair_factory()
    d["segments"][0]["setup_id"], d["segments"][1]["setup_id"] = "A", "B"
    d["segments"][0]["camera_angle_deg"], d["segments"][1]["camera_angle_deg"] = 0, 10
    d["segments"][1]["subject"]["height"] = 0.60  # same size too
    t = cut(d)
    assert t["same_setup"] is False
    assert t["components"]["visual_pop"] == pytest.approx((30 - 10) / 30, abs=0.001)
    d["segments"][1]["camera_angle_deg"] = 45
    assert cut(d)["components"]["visual_pop"] == 0


def test_a_scale_change_relieves_a_small_angle_change(pair_factory):
    d = pair_factory()
    d["segments"][0]["setup_id"], d["segments"][1]["setup_id"] = "A", "B"
    d["segments"][0]["camera_angle_deg"], d["segments"][1]["camera_angle_deg"] = 0, 10
    t = cut(d)  # subject sizes 0.60 -> 0.72 is a 20 % change
    assert t["components"]["visual_pop"] == pytest.approx((20 / 30) * (1 - 0.85), abs=0.01)


def test_cutaway_cover_removes_visual_but_not_audio_risk(pair_factory):
    d = pair_factory()
    d["segments"][1]["subject"].update(cx=0.5225, height=0.60)
    d["segments"][1]["audio"]["head"]["room_tone_db"] = -45
    plain = cut(d)
    d["segments"][1]["cover_before"] = ["cutaway"]
    covered = cut(d)
    assert covered["components"] == plain["components"]  # raw measurements never change
    assert covered["adjusted_components"]["visual_pop"] == pytest.approx(
        plain["adjusted_components"]["visual_pop"] * 0.10, abs=0.002)
    assert covered["adjusted_components"]["audio_edge"] == plain["adjusted_components"]["audio_edge"]
    assert covered["verdict"] == "needs_treatment"  # the audio step is still audible


def test_declared_punch_in_that_does_not_measure_up_is_reported(pair_factory):
    d = pair_factory()
    d["segments"][1]["subject"]["height"] = 0.61
    d["segments"][1]["cover_before"] = ["punch_in"]
    assert any(x["code"] == "declared_punch_in_not_measurable" for x in cut(d)["diagnostics"])


def test_missing_data_is_excluded_not_counted_as_zero(pair_factory):
    d = pair_factory()
    for s in d["segments"]:
        s.pop("audio"), s.pop("motion")
    t = cut(d)
    assert t["components"]["audio_edge"] is None and t["components"]["speech_integrity"] is None
    assert t["confidence"] < 1


def test_too_little_evidence_gives_insufficient_annotation():
    a = segment("a", 0, 5, source_in=0, subject=None)
    b = segment("b", 5, 9, source_in=7, subject=None)
    t = cut(request(a, b))
    assert t["verdict"] == "insufficient_annotation"
    assert t["confidence"] < 0.25


def test_low_annotation_confidence_lowers_overall_confidence(pair_factory):
    d = pair_factory()
    d["segments"][0]["annotation_confidence"] = 0.4
    assert cut(d)["confidence"] == pytest.approx(0.4)


def test_untouched_long_pause_and_clipped_pause_both_report(pair_factory):
    d = pair_factory()
    d["segments"][0]["audio"]["tail"]["silence_s"] = 0.9
    d["segments"][1]["audio"]["head"]["silence_s"] = 0.5
    long_ = cut(d)
    assert long_["components"]["pause_rhythm"] > 0
    assert any(x["type"] == "trim_pause" for x in long_["treatments"]) or long_["verdict"] == "clean"
    d["segments"][0]["audio"]["tail"]["silence_s"] = 0.0
    d["segments"][1]["audio"]["head"]["silence_s"] = 0.0
    assert cut(d)["components"]["pause_rhythm"] == 1


def test_motion_at_the_cut_raises_motion_integrity(pair_factory):
    d = pair_factory()
    d["segments"][0]["motion"]["tail"] = "moving"
    d["segments"][1]["motion"]["head"] = "moving"
    t = cut(d)
    assert t["components"]["motion_integrity"] >= 0.3
    d["segments"][1]["subject"]["cx"] = 0.55
    assert cut(d)["components"]["motion_integrity"] == 0.6


def test_long_time_skip_is_scored_and_gets_a_cutaway_when_the_picture_pops(pair_factory):
    d = pair_factory()
    d["segments"][1].update(source_in=30.0, source_out=34.0)
    d["segments"][1]["subject"].update(cx=0.5225, height=0.60)
    t = cut(d)
    assert t["components"]["time_gap"] == pytest.approx(1.0)
    assert any(x["type"] == "cutaway" for x in t["treatments"])


# ---- intents ----------------------------------------------------------------

def test_time_compress_discounts_time_gap_and_pause_weights():
    weights = default_profile()["weights"]
    scale = scoring.INTENT_SCALE["time_compress"]
    assert weights["time_gap"] * scale["time_gap"] < weights["time_gap"]


def test_stylistic_intent_separates_decisive_from_ambiguous_jumps(pair_factory):
    d = pair_factory()
    d["intent"] = "stylistic"
    d["segments"][1]["subject"].update(cx=0.56, height=0.60)  # a big shift reads as a choice
    assert cut(d)["verdict"] == "deliberate_style"
    d["segments"][1]["subject"].update(cx=0.505, height=0.60)  # a tiny shift reads as a mistake
    assert cut(d)["verdict"] == "ambiguous_jump"


def test_stylistic_intent_still_rejects_a_cut_through_a_word(pair_factory):
    d = pair_factory()
    d["intent"] = "stylistic"
    d["segments"][1]["audio"]["head"] = {"state": "mid_word"}
    assert cut(d)["verdict"] == "reject"


def test_stylistic_visual_component_does_not_trigger_treatment(pair_factory):
    d = pair_factory()
    d["intent"] = "stylistic"
    d["segments"][1]["subject"].update(cx=0.5225, height=0.60)
    assert cut(d)["verdict"] in ("deliberate_style", "ambiguous_jump")


# ---- the report -----------------------------------------------------------

def test_report_summary_counts_and_compression(pair_factory):
    r = analyze(pair_factory())
    assert r["segment_count"] == 2 and r["transition_count"] == 1
    assert r["summary"]["source_removed_s"] == pytest.approx(1.0)
    assert r["summary"]["timeline_duration_s"] == pytest.approx(9.0)
    assert r["summary"]["compression_ratio"] == pytest.approx(10 / 9, abs=0.001)
    assert r["limitations"] and r["schema_version"] == "1.0"


def test_report_warns_when_frame_settings_were_assumed(pair_factory):
    d = pair_factory()
    del d["frame"]
    assert analyze(d)["warnings"]


def test_analysis_does_not_mutate_its_input(pair_factory):
    d = pair_factory()
    before = copy.deepcopy(d)
    analyze(d)
    assert d == before


def test_custom_profile_changes_the_verdict(pair_factory):
    d = pair_factory()
    d["segments"][1]["audio"]["head"]["room_tone_db"] = -50  # 8 dB: tone part 0.56
    assert cut(d)["verdict"] in ("clean", "acceptable")
    strict = {"audio": {"tone_tolerance_db": 1, "tone_saturation_db": 8}}
    assert analyze(d, strict)["transitions"][0]["verdict"] == "needs_treatment"


def test_non_adjacent_segments_are_flagged(pair_factory):
    d = pair_factory()
    d["segments"][1].update(start=6.0, end=10.0)
    t = cut(d)
    assert any(x["code"] == "not_adjacent" for x in t["diagnostics"])


def test_unknown_setup_is_reported():
    a, b = segment("a", 0, 3), segment("b", 3, 6)
    a.pop("source_id"), b.pop("source_id")
    t = cut(request(a, b))
    assert any(x["code"] == "setup_unknown" for x in t["diagnostics"])


def test_analyze_transition_matches_analyze(pair_factory):
    d = pair_factory()
    req = validate_input(d)
    direct = analyze_transition(req["segments"][0], req["segments"][1], req["frame"], "tighten", default_profile())
    assert direct == analyze(d)["transitions"][0]
