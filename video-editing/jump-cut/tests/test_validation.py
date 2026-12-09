import copy

import pytest

from conftest import request, segment
from jump_cut import InputError, validate_input


def two(**kw):
    return request(segment("a", 0, 5, source_in=0), segment("b", 5, 8, source_in=6), **kw)


def test_valid_request_is_normalised():
    out = validate_input(two())
    assert out["intent"] == "tighten" and len(out["segments"]) == 2
    assert out["segments"][0]["duration"] == 5 and out["segments"][0]["speed"] == 1.0


def test_missing_frame_is_assumed_and_reported():
    data = two()
    del data["frame"]
    out = validate_input(data)
    assert out["frame_assumed"] is True and out["frame"]["fps"] == 25.0


@pytest.mark.parametrize("mutate,message", [
    (lambda d: d.update(intent="boomerang"), "intent"),
    (lambda d: d.update(extra=1), "unknown keys"),
    (lambda d: d.__setitem__("segments", d["segments"][:1]), "at least two"),
    (lambda d: d["segments"][1].update(start=4.0, end=7.0), "chronological"),
    (lambda d: d["segments"][1].update(id="a"), "duplicates"),
    (lambda d: d["segments"][0].update(end=0), "end must exceed start"),
    (lambda d: d["segments"][0].update(speed=0), "speed"),
    (lambda d: d["segments"][0].update(source_out=99), "does not match timeline duration"),
    (lambda d: d["segments"][0].pop("source_id"), "require source_id"),
    (lambda d: d["segments"][0].pop("source_out"), "supplied together"),
    (lambda d: d["segments"][0].update(subject={"cx": 1.5, "cy": 0.4, "height": 0.5}), "cx"),
    (lambda d: d["segments"][0].update(subject={"cx": 0.5, "cy": 0.4}), "height"),
    (lambda d: d["segments"][0].update(cover_before=["magic"]), "cover_before"),
    (lambda d: d["segments"][0].update(cover_before=["cutaway", "cutaway"]), "duplicates"),
    (lambda d: d["segments"][0].update(audio={"head": {"state": "yelling"}}), "state"),
    (lambda d: d["segments"][0].update(audio={"middle": {}}), "unknown keys"),
    (lambda d: d["segments"][0].update(motion={"head": "flying"}), "motion"),
    (lambda d: d["segments"][0].update(applied_scale=0.5), "applied_scale"),
    (lambda d: d["segments"][0].update(annotation_confidence=2), "annotation_confidence"),
    (lambda d: d["frame"].update(fps=0), "fps"),
    (lambda d: d["frame"].update(width=10.5), "width"),
])
def test_invalid_input_is_rejected_with_a_reason(mutate, message):
    data = copy.deepcopy(two())
    mutate(data)
    with pytest.raises(InputError, match=message):
        validate_input(data)


def test_booleans_and_strings_are_not_numbers():
    data = two()
    data["segments"][0]["start"] = True
    with pytest.raises(InputError):
        validate_input(data)
    data = two()
    data["segments"][0]["end"] = "5"
    with pytest.raises(InputError):
        validate_input(data)


def test_speed_is_applied_to_the_source_check():
    a = segment("a", 0, 5, source_in=0, source_out=10)
    a["speed"] = 2.0
    out = validate_input(request(a, segment("b", 5, 8, source_in=20)))
    assert out["segments"][0]["speed"] == 2.0


def test_shared_timeline_shots_are_checked_by_the_common_contract():
    shots = [{"id": "s1", "start_seconds": 0, "end_seconds": 4, "label": "x"}]
    # the shared contract needs more than the jump-cut fields; invalid shots surface as InputError
    with pytest.raises(InputError):
        validate_input({"title": "t", "shots": shots})


def test_input_must_be_an_object():
    with pytest.raises(InputError):
        validate_input([])
