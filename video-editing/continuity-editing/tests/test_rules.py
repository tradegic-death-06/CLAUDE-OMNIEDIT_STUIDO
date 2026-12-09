import pytest

from continuity_editing import rules
from continuity_editing.profiles import default_profile
from conftest import shot

P = default_profile()


def test_axis_is_binary_and_none_without_data():
    assert rules.axis(shot("a", 0, 1, axis_side="A"), shot("b", 1, 2, axis_side="A")) == 0.0
    assert rules.axis(shot("a", 0, 1, axis_side="A"), shot("b", 1, 2, axis_side="B")) == 1.0
    assert rules.axis(shot("a", 0, 1), shot("b", 1, 2, axis_side="B")) is None


@pytest.mark.parametrize("out,inc,expected", [
    ("left", "right", 1.0), ("right", "left", 1.0), ("left", "left", 0.0),
    ("toward", "away", 0.5), ("static", "left", 0.0), ("left", "toward", 0.3)])
def test_screen_direction(out, inc, expected):
    a = shot("a", 0, 1, screen_direction={"tail": out})
    b = shot("b", 1, 2, screen_direction={"head": inc})
    assert rules.screen_direction(a, b) == expected


def test_screen_direction_skips_different_subjects_and_missing_data():
    a = shot("a", 0, 1, subject_id="x", screen_direction={"tail": "left"})
    b = shot("b", 1, 2, subject_id="y", screen_direction={"head": "right"})
    assert rules.screen_direction(a, b) is None
    assert rules.screen_direction(shot("a", 0, 1), b) is None


def test_eyeline_requires_a_reverse_shot_flag():
    a = shot("a", 0, 1, eyeline={"direction": "left"})
    b = shot("b", 1, 2, eyeline={"direction": "left"})
    assert rules.eyeline(a, b, P) is None
    b["reverse_shot"] = True
    assert rules.eyeline(a, b, P) == 1.0
    b["eyeline"]["direction"] = "right"
    assert rules.eyeline(a, b, P) == 0.0


def test_eyeline_height_ramp_is_capped_at_point_eight():
    a = shot("a", 0, 1, eyeline={"elevation_deg": 0})
    for diff, expected in ((5, 0.0), (15, 0.4), (25, 0.8), (60, 0.8)):
        b = shot("b", 1, 2, reverse_shot=True, eyeline={"elevation_deg": diff})
        assert rules.eyeline(a, b, P) == pytest.approx(expected)


def test_action_gap_and_ramps():
    a = shot("a", 0, 1, action={"id": "x", "phase_start": 0.0, "phase_end": 0.5})
    b = shot("b", 1, 2, action={"id": "x", "phase_start": 0.5, "phase_end": 0.9})
    assert rules.action_gap(a, b) == 0.0 and rules.action_match(0.0, P) == 0.0
    assert rules.action_match(0.30, P) == 1.0 and rules.action_match(0.175, P) == pytest.approx(0.5)
    assert rules.action_match(-0.20, P) == 1.0 and rules.action_match(-0.04, P) == 0.0
    b["action"]["id"] = "y"
    assert rules.action_gap(a, b) is None and rules.action_match(None, P) is None


def test_angle_size_rule_shortfall_and_relief():
    base = {"subject_id": "m", "camera_angle_deg": 0}
    a = shot("a", 0, 1, shot_size="medium", **base)
    same = shot("b", 1, 2, shot_size="medium", subject_id="m", camera_angle_deg=15)
    assert rules.angle_size_rule(a, same, P) == pytest.approx(0.5)
    step = shot("b", 1, 2, shot_size="medium_close", subject_id="m", camera_angle_deg=15)
    assert rules.angle_size_rule(a, step, P) == pytest.approx(0.25)
    far = shot("b", 1, 2, shot_size="wide", subject_id="m", camera_angle_deg=0)
    assert rules.angle_size_rule(a, far, P) == 0.0
    assert rules.angle_size_rule(a, shot("b", 1, 2, shot_size="medium", subject_id="m"), P) is None


def test_angle_delta_is_circular():
    a, b = shot("a", 0, 1, camera_angle_deg=350), shot("b", 1, 2, camera_angle_deg=20)
    assert rules.angle_delta(a, b) == 30.0


def test_position_shift_and_ramp():
    a = shot("a", 0, 1, screen_x=0.3, shot_size="medium")
    b = shot("b", 1, 2, screen_x=0.7, shot_size="medium")
    shift, risk = rules.position(a, b, P)
    assert shift == 0.4 and risk == 1.0
    b["screen_x"] = 0.35
    assert rules.position(a, b, P)[1] == 0.0


def test_item_mismatches_critical_and_risk():
    a = shot("a", 0, 1, props={"cup": "full", "note": "folded"}, critical_props=["note"])
    b = shot("b", 1, 2, props={"cup": "half", "note": "open", "pen": "capped"})
    found = rules.item_mismatches(a, b, "props")
    assert {m["item"]: m["critical"] for m in found} == {"cup": False, "note": True}
    assert rules.item_risk(found, P) == 1.0
    assert rules.item_risk(found[:1], P) == 0.5
    assert rules.item_risk([], P) == 0.0
    assert rules.item_mismatches(a, shot("c", 2, 3), "props") is None
    assert rules.item_mismatches(a, shot("c", 2, 3, props={"pen": "x"}), "props") is None


def test_lighting_takes_the_worst_cue():
    a = shot("a", 0, 1, lighting={"color_temp_k": 5600, "exposure_ev": 0.0, "key_azimuth_deg": 350})
    b = shot("b", 1, 2, lighting={"color_temp_k": 5700, "exposure_ev": 0.9, "key_azimuth_deg": 20})
    d = rules.lighting_deltas(a, b)
    assert d == {"temp_k": 100, "ev": 0.9, "azimuth_deg": 30}
    assert rules.lighting(d, P) == pytest.approx(0.5, abs=0.01)
    assert rules.lighting({}, P) is None


def test_sound_components():
    a = shot("a", 0, 1, sound={"room_tone_db": -50, "ambience_id": "room", "music_id": "m1"})
    b = shot("b", 1, 2, sound={"room_tone_db": -44, "ambience_id": "room", "music_id": "m1"})
    delta = rules.tone_delta(a, b)
    assert delta == 6 and rules.sound(a, b, delta, P) == pytest.approx(0.5)
    b["sound"]["ambience_id"] = "street"
    assert rules.sound(a, b, delta, P) == 1.0
    assert rules.sound(shot("a", 0, 1), b, None, P) is None


def test_time_of_day_is_circular():
    mk = lambda t: shot("x", 0, 1, time_of_day=t)
    assert rules.time_of_day(mk("noon"), mk("noon")) == 0.0
    assert rules.time_of_day(mk("night"), mk("dawn")) == 0.5
    assert rules.time_of_day(mk("morning"), mk("dusk")) == 1.0
    assert rules.time_of_day(shot("x", 0, 1), mk("dusk")) is None
