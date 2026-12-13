import json
from pathlib import Path
import pytest
from cutting_on_action.engine import analyze

ROOT = Path(__file__).parents[1]
def load(name):
    return json.loads((ROOT / "examples" / name).read_text())

def test_matched_action_ranks_candidate():
    result = analyze(load("matched_action.json"))
    candidate = result["transitions"][0]["candidates"][0]
    assert candidate["continuity_score"] > 90
    assert candidate["incoming_frame_offset"] == -24

def test_mismatch_emits_diagnostics():
    candidate = analyze(load("mismatched_action.json"))["transitions"][0]["candidates"][0]
    assert candidate["continuity_score"] < 70
    assert len(candidate["diagnostics"]) >= 2

def test_no_correspondence_is_explicit():
    data = load("matched_action.json")
    data["shots"][1]["action_events"][0]["action_id"] = "different"
    assert analyze(data)["transitions"][0]["status"] == "no_corresponding_action"

def test_multiple_shots_create_adjacent_transitions():
    data = load("matched_action.json")
    data["shots"].append({"shot_id":"third","duration_frames":40,"action_events":[
        {"event_id":"e3","action_id":"door_open","phase":"movement","frame":10}]})
    assert len(analyze(data)["transitions"]) == 2

def test_phase_bridge_allowed_but_backward_jump_rejected():
    data = load("matched_action.json")
    data["shots"][1]["action_events"][0]["phase"] = "contact"
    assert analyze(data)["transitions"][0]["candidate_count"] == 1
    data["shots"][1]["action_events"][0]["phase"] = "preparation"
    assert analyze(data)["transitions"][0]["candidate_count"] == 0

@pytest.mark.parametrize("fps", [0, 241])
def test_invalid_fps(fps):
    data = load("matched_action.json")
    data["frame_rate"] = fps
    with pytest.raises(ValueError):
        analyze(data)

def test_out_of_range_frame_rejected():
    data = load("matched_action.json")
    data["shots"][0]["action_events"][0]["frame"] = 100
    with pytest.raises(ValueError):
        analyze(data)

def test_unknown_phase_rejected():
    data = load("matched_action.json")
    data["shots"][0]["action_events"][0]["phase"] = "floating"
    with pytest.raises(ValueError):
        analyze(data)

def test_invalid_vector_rejected():
    data = load("matched_action.json")
    data["shots"][0]["action_events"][0]["position"] = [1]
    with pytest.raises(ValueError):
        analyze(data)

def test_missing_optional_metadata_uses_neutral_prior():
    data = load("matched_action.json")
    event = data["shots"][0]["action_events"][0]
    event.pop("position"); event.pop("motion_vector"); event.pop("velocity")
    candidate = analyze(data)["transitions"][0]["candidates"][0]
    assert candidate["metrics"]["position_distance"] is None

def test_candidate_limit():
    data = load("matched_action.json")
    first = data["shots"][0]["action_events"][0]
    data["shots"][0]["action_events"] = [dict(first, event_id=f"w{i}", frame=30 + i) for i in range(5)]
    data["analysis_options"]["maximum_candidates"] = 2
    assert len(analyze(data)["transitions"][0]["candidates"]) == 2

def test_video_decoding_is_not_claimed():
    assert analyze(load("matched_action.json"))["video_decoding_performed"] is False
