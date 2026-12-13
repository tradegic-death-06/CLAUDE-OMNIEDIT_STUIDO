import copy

import pytest

from multicam_editing import InputError, validate_input
from conftest import angle, request, seg


def bad(make, edit, fragment):
    data = make()
    edit(data)
    with pytest.raises(InputError, match=fragment):
        validate_input(data)


def test_valid_request_is_normalised(make):
    out = validate_input(make())
    assert list(out["angles"]) == ["wide", "host"] and out["intent"] == "conversation"
    assert out["angles"]["host"]["primary_subject"] == "host"
    assert out["angles"]["wide"]["primary_subject"] == "host"  # first listed subject
    assert out["segments"][0]["duration"] == 4 and out["segments"][0]["covers"] == []
    assert len(out["speech"]) == 1 and out["frame_assumed"] is False


def test_validation_does_not_mutate_the_input(make):
    data = make()
    snapshot = copy.deepcopy(data)
    validate_input(data)
    assert data == snapshot


def test_frame_defaults_are_assumed_and_flagged(make):
    data = make()
    del data["frame"]
    out = validate_input(data)
    assert out["frame_assumed"] is True and out["frame"]["fps"] == 25.0


def test_top_level_frame_rate_counts_as_a_supplied_rate(make):
    data = make()
    del data["frame"]
    data["frame_rate"] = 30
    assert validate_input(data)["frame"]["fps"] == 30 and not validate_input(data)["frame_assumed"]


@pytest.mark.parametrize("edit,fragment", [
    (lambda d: d.update(extra=1), "unknown keys"),
    (lambda d: d.update(intent="sports"), "intent must be one of"),
    (lambda d: d.update(angles=d["angles"][:1]), "at least two angles"),
    (lambda d: d.update(segments=d["segments"][:1]), "at least two segments"),
    (lambda d: d.pop("angles"), "at least two angles"),
    (lambda d: d["angles"][1].update(id="wide"), "duplicates"),
    (lambda d: d["angles"][0].update(id=""), "non-empty text"),
    (lambda d: d["angles"][0].update(bogus=1), "unknown keys"),
    (lambda d: d["angles"][0].update(shot_size="huge"), "shot_size must be one of"),
    (lambda d: d["angles"][0].update(axis_side="C"), "axis_side must be one of"),
    (lambda d: d["angles"][0].update(look="up"), "look must be one of"),
    (lambda d: d["angles"][0].update(camera_angle_deg=True), "finite number"),
    (lambda d: d["angles"][0].update(camera_angle_deg="10"), "finite number"),
    (lambda d: d["angles"][0].update(camera_angle_deg=400), "<= 360"),
    (lambda d: d["angles"][0].update(subjects="host"), "subjects must be a list"),
    (lambda d: d["angles"][0].update(subjects=["a", "a"]), "duplicates"),
    (lambda d: d["angles"][0].update(primary_subject="nobody"), "listed in subjects"),
    (lambda d: d["angles"][0].update(annotation_confidence=1.5), "<= 1"),
    (lambda d: d["angles"][0].update(sync={"method": "magic"}), "sync.method must be one of"),
    (lambda d: d["angles"][0].update(sync={}), "sync.method must be one of"),
    (lambda d: d["angles"][0].update(sync={"method": "clap", "drift_ppm": -1}), ">= 0"),
    (lambda d: d["angles"][0].update(sync={"method": "clap", "typo": 1}), "unknown keys"),
    (lambda d: d["angles"][0].update(available=[]), "non-empty list"),
    (lambda d: d["angles"][0].update(available=[{"start": 5, "end": 5}]), "end must exceed start"),
    (lambda d: d["angles"][0].update(available=[{"start": 0, "end": 5}, {"start": 4, "end": 9}]), "sorted"),
    (lambda d: d["angles"][0].update(color={}), "non-empty object"),
    (lambda d: d["angles"][0].update(color={"temp_k": 10}), ">= 1000"),
    (lambda d: d["angles"][0].update(audio={"room_tone_db": 50}), "<= 6"),
    (lambda d: d["segments"][0].update(angle="ghost"), "not a declared angle"),
    (lambda d: d["segments"][0].update(end=0), "end must exceed start"),
    (lambda d: d["segments"][0].update(start=-1), ">= 0"),
    (lambda d: d["segments"][1].update(id="s1"), "duplicates"),
    (lambda d: d["segments"][1].update(start=3), "non-overlapping"),
    (lambda d: d["segments"][0].update(covers=["magic"]), "covers"),
    (lambda d: d["segments"][0].update(covers=["graded", "graded"]), "without duplicates"),
    (lambda d: d["segments"][0].update(bogus=1), "unknown keys"),
    (lambda d: d.update(speech={"start": 0}), "must be a list"),
    (lambda d: d.update(speech=[{"start": 0, "end": 1}]), "speaker_id"),
    (lambda d: d.update(speech=[{"start": 2, "end": 1, "speaker_id": "x"}]), "end must exceed start"),
    (lambda d: d.update(frame={"fps": 0}), ">= 1"),
    (lambda d: d.update(frame={"fps": float("nan")}), "finite"),
    (lambda d: d.update(frame="25"), "frame must be an object"),
])
def test_invalid_input_is_rejected_with_the_field_name(make, edit, fragment):
    bad(make, edit, fragment)


def test_non_object_input_is_rejected():
    with pytest.raises(InputError, match="JSON object"):
        validate_input([])


def test_speech_is_sorted_and_may_be_empty(make):
    data = make()
    data["speech"] = [{"start": 5, "end": 6, "speaker_id": "b"}, {"start": 1, "end": 2, "speaker_id": "a"}]
    assert [s["speaker_id"] for s in validate_input(data)["speech"]] == ["a", "b"]
    data["speech"] = []
    assert validate_input(data)["speech"] == []


def test_touching_segments_and_overlapping_speech_are_allowed(make):
    data = make()
    data["speech"] = [{"start": 0, "end": 5, "speaker_id": "a"}, {"start": 3, "end": 7, "speaker_id": "b"}]
    assert len(validate_input(data)["segments"]) == 2


def test_too_many_segments_are_refused():
    angles = [angle("a"), angle("b")]
    segments = [seg(f"s{i}", "a" if i % 2 else "b", i, i + 1) for i in range(5001)]
    with pytest.raises(InputError, match="at most 5000"):
        validate_input(request(angles, segments))
