import pytest
from omniedit_common.models import Finding, Report, Shot, Timeline, Transition
from omniedit_common.validation import validate_timeline, timeline_from_legacy
from omniedit_common.timeline import seconds_to_frames, frames_to_seconds, derive_duration
from omniedit_common.reporting import render_json, render_markdown

def sample():
    return Timeline([Shot("a", 0, 1), Shot("b", 1, 2)], [Transition("t", "a", "b", 1)], 2, 24, "Demo")

def test_round_trip():
    value = sample()
    assert validate_timeline(value) == value
    assert Timeline.from_dict(value.to_dict()) == value
    assert derive_duration(value) == 2

def test_legacy_adapter():
    value = timeline_from_legacy({"shots": [{"id": "a", "start_seconds": 0, "end_seconds": 1}, {"id": "b", "start_seconds": 1, "end_seconds": 2}], "duration_seconds": 2})
    assert value.shots[1].start == 1

@pytest.mark.parametrize("payload", [{"shots": []}, {"shots": [{"id": "x", "start": 0, "end": 1}, {"id": "x", "start": 1, "end": 2}]}, {"shots": [{"id": "x", "start": 2, "end": 1}]}, {"shots": [{"id": "x", "start": 0, "end": 3}], "duration": 2}])
def test_invalid(payload):
    with pytest.raises(ValueError):
        validate_timeline(Timeline.from_dict(payload))

def test_frames():
    assert seconds_to_frames(1, 23.976) == 24
    assert seconds_to_frames(1, 25, "floor") == 25
    assert frames_to_seconds(48, 24) == 2

def test_report():
    report = Report("Demo", [Finding("warning", "GAP", "Gap")], {"score": None}, [], [])
    assert '"title": "Demo"' in render_json(report)
    assert "GAP" in render_markdown(report)
    assert "unknown" in render_markdown(report)
