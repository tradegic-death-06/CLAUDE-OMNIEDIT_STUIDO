import pytest

from continuity_editing import InputError, validate_input
from conftest import request, shot


def ok():
    return request(shot("a", 0, 2), shot("b", 2, 4))


def test_minimal_request_is_normalised():
    out = validate_input(ok())
    assert [s["id"] for s in out["shots"]] == ["a", "b"] and out["intent"] == "dialogue"
    assert out["shots"][0]["scene_id"] == "s" and out["frame"]["fps"] == 25.0


def test_default_frame_is_assumed_and_flagged():
    data = ok()
    del data["frame"]
    out = validate_input(data)
    assert out["frame_assumed"] is True and out["frame"]["width"] == 1920


def test_frame_rate_alias_is_accepted():
    data = ok()
    del data["frame"]
    data["frame_rate"] = 30
    out = validate_input(data)
    assert out["frame"]["fps"] == 30.0 and out["frame_assumed"] is False


def test_shared_timeline_aliases_are_mapped():
    data = {"title": "t", "frame_rate": 25, "duration_seconds": 4,
            "shots": [{"id": "a", "start_seconds": 0, "end_seconds": 2},
                      {"id": "b", "start_seconds": 2, "end_seconds": 4}]}
    assert validate_input(data)["shots"][1]["start"] == 2.0


@pytest.mark.parametrize("mutate,fragment", [
    (lambda d: d.update(shots=d["shots"][:1]), "at least two shots"),
    (lambda d: d["shots"][1].update(id="a"), "[Dd]uplicate"),
    (lambda d: d["shots"][1].update(start=1.0), "chronological"),
    (lambda d: d["shots"][0].update(end=0), "end must be greater than start"),
    (lambda d: d["shots"][0].update(bogus=1), "unknown keys"),
    (lambda d: d.update(intent="drama"), "intent must be one of"),
    (lambda d: d["shots"][0].update(shot_size="huge"), "shot_size"),
    (lambda d: d["shots"][0].update(axis_side="C"), "axis_side"),
    (lambda d: d["shots"][0].update(screen_x=True), "finite number"),
    (lambda d: d["shots"][0].update(screen_x="0.5"), "finite number"),
    (lambda d: d["shots"][0].update(reverse_shot="yes"), "true or false"),
    (lambda d: d["shots"][0].update(action={"id": "x", "phase_start": 0.6, "phase_end": 0.2}), "phase_end"),
    (lambda d: d["shots"][0].update(props={}), "non-empty"),
    (lambda d: d["shots"][0].update(lighting={"color_temp_k": 50}), ">= 1000"),
    (lambda d: d["shots"][0].update(time_of_day="teatime"), "time_of_day"),
    (lambda d: d["shots"][0].update(covers=["cutaway", "cutaway"]), "duplicates"),
    (lambda d: d["shots"][0].update(covers=["wipe"]), "covers"),
    (lambda d: d["shots"][0].update(annotation_confidence=1.5), "<= 1"),
    (lambda d: d.update(frame={"fps": 0}), "frame.fps"),
])
def test_invalid_input_is_rejected_with_a_named_field(mutate, fragment):
    data = ok()
    mutate(data)
    with pytest.raises(InputError, match=fragment):
        validate_input(data)


def test_non_object_and_missing_shots_are_rejected():
    for bad in ([], "x", {"project": "p"}):
        with pytest.raises(InputError):
            validate_input(bad)


def test_camera_angle_360_wraps_to_zero():
    data = ok()
    data["shots"][0]["camera_angle_deg"] = 360
    assert validate_input(data)["shots"][0]["camera_angle_deg"] == 0
