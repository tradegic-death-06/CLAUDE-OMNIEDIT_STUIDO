import math

import pytest

from conftest import segment
from jump_cut import default_profile, geometry
from jump_cut import audio

FRAME = {"fps": 25, "width": 1920, "height": 1080}


def sub(cx, cy, h):
    return {"id": "x", "applied_scale": 1.0, "subject": {"cx": cx, "cy": cy, "height": h}}


def test_displacement_uses_frame_heights():
    # 0.1 of the width at 16:9 is 0.1778 frame heights
    d = geometry.displacement(sub(0.4, 0.5, 0.6), sub(0.5, 0.5, 0.6), 16 / 9)
    assert d == pytest.approx(0.1 * 16 / 9)
    d = geometry.displacement(sub(0.5, 0.4, 0.6), sub(0.5, 0.5, 0.6), 16 / 9)
    assert d == pytest.approx(0.1)


def test_displacement_and_scale_are_none_without_subjects():
    assert geometry.displacement({}, sub(0.5, 0.5, 0.6), 1.7) is None
    assert geometry.scale_change(sub(0.5, 0.5, 0.6), {}) is None


def test_scale_change_is_symmetric_and_relative():
    a, b = sub(0.5, 0.5, 0.60), sub(0.5, 0.5, 0.75)
    assert geometry.scale_change(a, b) == pytest.approx(0.25)
    assert geometry.scale_change(b, a) == pytest.approx(0.25)
    assert geometry.scale_change(a, a) == 0


@pytest.mark.parametrize("a,b,expected", [(10, 40, 30), (350, 10, 20), (0, 180, 180), (359, 1, 2)])
def test_angle_delta_wraps_around(a, b, expected):
    assert geometry.angle_delta({"camera_angle_deg": a}, {"camera_angle_deg": b}) == pytest.approx(expected)


def test_angle_delta_none_when_missing():
    assert geometry.angle_delta({"camera_angle_deg": 5}, {}) is None


def test_same_setup_prefers_setup_id_then_source():
    assert geometry.same_setup({"setup_id": "A", "source_id": "x"}, {"setup_id": "A", "source_id": "y"}) is True
    assert geometry.same_setup({"source_id": "x"}, {"source_id": "y"}) is False
    assert geometry.same_setup({}, {"source_id": "y"}) is None


def test_source_gap_requires_same_source():
    a = segment("a", 0, 5, source_in=10, source_out=15)
    b = segment("b", 5, 9, source_in=16.5, source_out=20.5)
    assert geometry.source_gap(a, b) == pytest.approx(1.5)
    b["source_id"] = "other.mp4"
    assert geometry.source_gap(a, b) is None


def test_max_punch_in_is_the_smaller_pixel_ratio():
    assert geometry.max_punch_in({"width": 3840, "height": 2160}, FRAME) == 2.0
    assert geometry.max_punch_in({"width": 1920, "height": 1080}, FRAME) == 1.0
    assert geometry.max_punch_in({"width": 2880, "height": 1080}, FRAME) == 1.0
    assert geometry.max_punch_in(None, FRAME) is None


def test_plan_punch_in_enlarges_the_larger_subject_with_smallest_sufficient_step():
    a, b = segment("a", 0, 1), segment("b", 1, 2)
    a["subject"]["height"], b["subject"]["height"] = 0.60, 0.62
    a["applied_scale"] = b["applied_scale"] = 1.0
    plan = geometry.plan_punch_in(a, b, FRAME, default_profile())
    assert plan["segment"] == "b" and plan["scale_factor"] == 1.15
    assert plan["reaches_target"] and plan["resulting_scale_change"] == pytest.approx(0.19, abs=0.005)


def test_plan_punch_in_none_when_already_reframed_or_unknown():
    a, b = segment("a", 0, 1), segment("b", 1, 2)
    a["subject"]["height"], b["subject"]["height"] = 0.60, 0.75
    a["applied_scale"] = b["applied_scale"] = 1.0
    assert geometry.plan_punch_in(a, b, FRAME, default_profile()) is None
    assert geometry.plan_punch_in({"id": "a"}, b, FRAME, default_profile()) is None


def test_plan_punch_in_warns_when_source_is_too_small():
    a = segment("a", 0, 1, resolution={"width": 1920, "height": 1080})
    b = segment("b", 1, 2, resolution={"width": 1920, "height": 1080})
    a["applied_scale"] = b["applied_scale"] = 1.0
    plan = geometry.plan_punch_in(a, b, FRAME, default_profile())
    assert plan["upscales_source"] is True and plan["source_limit"] == 1.0


def test_plan_punch_in_flags_a_crop_when_subject_would_leave_frame():
    a, b = segment("a", 0, 1), segment("b", 1, 2)
    a["subject"]["height"], b["subject"]["height"] = 0.9, 0.9
    a["applied_scale"] = b["applied_scale"] = 1.0
    plan = geometry.plan_punch_in(a, b, FRAME, default_profile())
    assert plan["crops_subject"] is True


def test_plan_punch_in_reports_when_no_step_reaches_the_target():
    profile = default_profile()
    profile["punch_in_steps"] = [1.02]
    a, b = segment("a", 0, 1), segment("b", 1, 2)
    a["applied_scale"] = b["applied_scale"] = 1.0
    plan = geometry.plan_punch_in(a, b, FRAME, profile)
    assert plan["reaches_target"] is False and plan["scale_factor"] == 1.02


# ---- audio -------------------------------------------------------------

P = default_profile()


def test_edge_mismatch_scales_between_tolerance_and_saturation():
    assert audio.edge_mismatch({"level_db": -20}, {"level_db": -22}, P) == 0
    mid = audio.edge_mismatch({"level_db": -20}, {"level_db": -29}, P)  # 9 dB: (9-3)/(15-3)
    assert mid == pytest.approx(0.5)
    assert audio.edge_mismatch({"level_db": -10}, {"level_db": -40}, P) == 1


def test_edge_mismatch_takes_the_worse_of_level_and_tone():
    value = audio.edge_mismatch({"level_db": -20, "room_tone_db": -58},
                                {"level_db": -20, "room_tone_db": -48}, P)
    assert value == pytest.approx((10 - 3) / (12 - 3))


def test_noise_state_floors_the_mismatch():
    assert audio.edge_mismatch({"state": "noise"}, {}, P) == 0.8
    assert audio.edge_mismatch({}, {}, P) is None


def test_speech_risk_takes_the_worst_edge():
    assert audio.speech_risk({"state": "pause"}, {"state": "mid_word"}) == 1.0
    assert audio.speech_risk({"state": "pause"}, {"state": "word_boundary"}) == 0.25
    assert audio.speech_risk({}, {}) is None


def test_pause_risk_flags_clipped_and_untouched_pauses():
    assert audio.pause_risk(0.25, P, "tighten") == 0
    assert audio.pause_risk(0.0, P, "tighten") == 1
    assert audio.pause_risk(0.06, P, "tighten") == pytest.approx(0.5)
    assert audio.pause_risk(1.2, P, "tighten") == pytest.approx(1.0)
    assert audio.pause_risk(1.2, P, "stylistic") == 0
    assert audio.pause_risk(None, P, "tighten") is None


def test_total_pause_needs_both_sides():
    assert audio.total_pause({"silence_s": 0.1}, {"silence_s": 0.2}) == pytest.approx(0.3)
    assert audio.total_pause({"silence_s": 0.1}, {}) is None


def test_crossfade_is_short_when_edges_match_and_longer_when_not():
    match = audio.crossfade_plan({"level_db": -20, "room_tone_db": -58}, {"level_db": -21, "room_tone_db": -58}, 25, P)
    far = audio.crossfade_plan({"level_db": -20, "room_tone_db": -58}, {"level_db": -21, "room_tone_db": -45}, 25, P)
    assert match["duration_ms"] == 10 and match["min_frames"] == 1
    assert far["duration_ms"] == 80 and far["min_frames"] == math.ceil(0.08 * 25)


def test_pause_plan_trims_to_target_and_splits_across_sides():
    plan = audio.pause_plan({"silence_s": 0.9}, {"silence_s": 0.3}, 1.2, P)
    assert plan["action"] == "trim" and plan["seconds"] == pytest.approx(0.95)
    assert plan["from_tail_s"] + plan["from_head_s"] == pytest.approx(0.95)
    assert plan["from_tail_s"] == pytest.approx(0.95 * 0.75, abs=0.001)


def test_pause_plan_adds_when_too_short_and_is_none_when_fine():
    add = audio.pause_plan({"silence_s": 0.0}, {"silence_s": 0.02}, 0.02, P)
    assert add["action"] == "add" and add["seconds"] == pytest.approx(0.23)
    assert audio.pause_plan({"silence_s": 0.1}, {"silence_s": 0.1}, 0.2, P) is None
    assert audio.pause_plan({}, {}, None, P) is None
