import pytest

from cutting_on_action import scoring
from cutting_on_action.validation import validate_input


def ev(phase="movement", frame=20, position=None, motion=None, velocity=None):
    return {"event_id": "e", "action_id": "a", "subject_id": "s", "phase": phase, "frame": frame,
            "position": position, "motion": motion, "velocity": velocity}


def test_phase_scores_and_rejection():
    assert scoring.phase(ev("movement"), ev("movement"), "seamless_continuity")[0] == 1.0
    assert scoring.phase(ev("movement"), ev("contact"), "seamless_continuity")[0] == 0.65
    assert scoring.phase(ev("movement"), ev("contact"), "accelerated_action")[0] == 0.9
    assert scoring.phase(ev("contact"), ev("movement"), "seamless_continuity")[0] == 0.35
    assert scoring.phase(ev("movement"), ev("preparation"), "seamless_continuity")[0] is None
    assert scoring.phase(ev("preparation"), ev("recovery"), "seamless_continuity")[0] is None


def test_position_scale_and_missing():
    assert scoring.position(ev(position=(0.5, 0.5)), ev(position=(0.5, 0.5)))[0] == 1.0
    value, m = scoring.position(ev(position=(0.0, 0.0)), ev(position=(0.175, 0.0)))
    assert value == pytest.approx(0.5) and m["position_distance"] == 0.175
    assert scoring.position(ev(position=(0, 0)), ev(position=(0.5, 0.5)))[0] == 0.0
    assert scoring.position(ev(), ev(position=(0, 0)))[0] is None


@pytest.mark.parametrize("a,b,expected", [
    ((1, 0), (1, 0), 1.0), ((1, 0), (0.94, 0.34), 1.0),      # 20 degrees is free
    ((1, 0), (0, 1), 0.0), ((1, 0), (-1, 0), 0.0),           # 90 and 180 degrees
    ((1, 0), (0.5, 0.5), 1 - (45 - 20) / 70)])
def test_direction_angle(a, b, expected):
    assert scoring.direction(ev(motion=a), ev(motion=b))[0] == pytest.approx(expected, abs=0.01)


def test_direction_still_cases():
    assert scoring.direction(ev(motion=(0.0, 0.0)), ev(motion=(0.01, 0.0)))[0] is None
    value, m = scoring.direction(ev(motion=(0.5, 0.0)), ev(motion=(0.0, 0.0)))
    assert value == 0.0 and m["one_still"]
    assert scoring.direction(ev(), ev(motion=(1, 0)))[0] is None


def test_direction_is_scale_independent():
    assert scoring.direction(ev(motion=(0.1, 0)), ev(motion=(5.0, 0)))[0] == 1.0


@pytest.mark.parametrize("va,vb,expected", [(0.8, 0.8, 1.0), (1.0, 0.85, 1.0), (1.0, 0.4, 0.0),
                                            (1.0, 0.7, 1 - (0.3 - 0.15) / 0.45), (0.01, 0.03, 1.0)])
def test_velocity_is_relative(va, vb, expected):
    assert scoring.velocity(ev(velocity=va), ev(velocity=vb))[0] == pytest.approx(expected, abs=0.01)


def test_velocity_scale_free_and_missing():
    assert scoring.velocity(ev(velocity=10), ev(velocity=5))[0] == scoring.velocity(ev(velocity=1), ev(velocity=0.5))[0]
    assert scoring.velocity(ev(velocity=1), ev())[0] is None


def test_room_uses_the_shorter_side():
    left = {"duration_frames": 100}
    right = {"duration_frames": 40}
    value, m = scoring.room(left, ev(frame=50), right, ev(frame=30), 25, 0.5)
    assert m["outgoing_room_s"] == 2.0 and m["incoming_room_s"] == pytest.approx(0.36)
    assert value == pytest.approx(0.72)
    assert scoring.room(left, ev(frame=2), right, ev(frame=0), 25, 0.5)[0] == pytest.approx(0.16)
    assert scoring.room(left, ev(frame=0), right, ev(frame=0), 25, 0.0)[0] == 1.0


def test_cut_point_prefers_the_action_and_penalises_stillness():
    on = scoring.cut_point(ev("movement"), ev("movement"), "seamless_continuity")[0]
    off = scoring.cut_point(ev("completion"), ev("completion"), "seamless_continuity")[0]
    assert on == 1.0 and off == 0.1
    assert scoring.cut_point(ev("movement", velocity=0.01), ev("movement", velocity=0.02), "seamless_continuity")[0] == 0.5
    assert scoring.cut_point(ev("contact"), ev("contact"), "dramatic_emphasis")[0] == 1.0
    assert scoring.cut_point(ev("contact"), ev("contact"), "seamless_continuity")[0] == 0.8


def test_framing_rule():
    a = {"camera_angle_deg": 0, "shot_size": "close"}
    assert scoring.framing(a, {"camera_angle_deg": 15, "shot_size": "close"})[0] == pytest.approx(0.5)
    assert scoring.framing(a, {"camera_angle_deg": 15, "shot_size": "medium_close"})[0] == pytest.approx(0.75)
    assert scoring.framing(a, {"camera_angle_deg": 15, "shot_size": "medium"})[0] == 1.0
    assert scoring.framing(a, {"camera_angle_deg": 90, "shot_size": "close"})[0] == 1.0
    assert scoring.framing(a, {"camera_angle_deg": 350, "shot_size": "close"})[0] == pytest.approx(1 - 20 / 30)
    assert scoring.framing(a, {"shot_size": "close"})[0] is None


def test_combine_drops_missing_components_instead_of_scoring_them_as_agreement():
    full = {k: 1.0 for k in scoring.COMPONENTS}
    assert scoring.combine(full) == (100.0, 1.0)
    partial = dict(full, framing=None, position=None, velocity=None)
    score, weight = scoring.combine(partial)
    assert score == 100.0 and weight == pytest.approx(1 - 0.10 - 0.12 - 0.13)
    bad = dict(partial, direction=0.0)
    assert scoring.combine(bad)[0] < 100.0
    assert scoring.combine({}) == (0.0, 0.0)


def test_weights_sum_to_one_and_grades():
    assert sum(scoring.WEIGHTS.values()) == pytest.approx(1.0)
    assert [scoring.grade(x) for x in (95, 80, 79.9, 60, 59.9, 0)] == ["strong", "strong", "workable", "workable", "weak", "weak"]


def test_validate_input_rejects_loose_types():
    base = {"shots": [{"shot_id": "a", "duration_frames": 10, "action_events": [{"event_id": "x", "phase": "movement", "frame": 1}]},
                      {"shot_id": "b", "duration_frames": 10, "action_events": [{"event_id": "y", "phase": "movement", "frame": 1}]}]}
    assert validate_input(base)["frame_rate"] == 25
    import copy
    for edit in (lambda d: d["shots"][0].update(duration_frames=True),
                 lambda d: d["shots"][0].update(duration_frames="10"),
                 lambda d: d["shots"][0]["action_events"][0].update(frame=1.5),
                 lambda d: d["shots"][0]["action_events"][0].update(frame="1"),
                 lambda d: d["shots"][0]["action_events"][0].update(velocity=True),
                 lambda d: d["shots"][0]["action_events"][0].update(velocity=-1),
                 lambda d: d["shots"][0]["action_events"][0].update(position=[0, True]),
                 lambda d: d["shots"][0]["action_events"][0].update(position=[0, 1, 2]),
                 lambda d: d["shots"][0]["action_events"][0].update(typo=1),
                 lambda d: d["shots"][0].update(typo=1), lambda d: d.update(typo=1),
                 lambda d: d["shots"][1].update(shot_id="a"),
                 lambda d: d["shots"][0]["action_events"].append(dict(d["shots"][0]["action_events"][0])),
                 lambda d: d["shots"][0].update(shot_size="huge"),
                 lambda d: d.update(analysis_options={"editorial_intent": "x"}),
                 lambda d: d.update(analysis_options={"maximum_candidates": 0}),
                 lambda d: d.update(analysis_options={"typo": 1}),
                 lambda d: d.update(analysis_options=[]), lambda d: d.update(shots=d["shots"][:1]),
                 lambda d: d.update(frame_rate=float("nan"))):
        data = copy.deepcopy(base)
        edit(data)
        with pytest.raises(ValueError):
            validate_input(data)
    with pytest.raises(ValueError):
        validate_input([])
