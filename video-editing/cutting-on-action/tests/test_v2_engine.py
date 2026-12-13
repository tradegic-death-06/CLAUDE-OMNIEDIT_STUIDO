import copy
import json
from pathlib import Path

import pytest

from cutting_on_action import analyze

ROOT = Path(__file__).parents[1]


def load(name="matched_action.json"):
    return json.loads((ROOT / "examples" / name).read_text())


def best(data):
    return analyze(data)["transitions"][0]["candidates"][0]


def test_matched_action_is_strong_with_full_components():
    c = best(load())
    assert c["grade"] == "strong" and c["continuity_score"] > 95 and c["diagnostics"] == []
    assert c["components"]["direction"] == 1.0 and c["confidence"] == 0.9
    assert c["edit"]["cut_out"] == {"shot_id": "wide", "frame": 42}
    assert c["edit"]["cut_in"] == {"shot_id": "close", "frame": 18}


def test_reversed_direction_is_reported_and_drops_the_score():
    c = best(load("mismatched_action.json"))
    assert c["grade"] == "weak" and c["metrics"]["motion_angle_deg"] > 160
    assert any("Screen direction reverses" in d for d in c["diagnostics"])
    result = analyze(load("mismatched_action.json"))
    assert result["transitions"][0]["status"] == "weak_candidates_only"
    assert result["summary"]["recommended_cut_count"] == 0 and result["summary"]["weak_only_count"] == 1


def test_analysis_is_deterministic_and_does_not_mutate_input():
    data = load()
    snapshot = copy.deepcopy(data)
    assert analyze(data) == analyze(data) and data == snapshot


def test_missing_measurements_lower_confidence_not_the_score():
    data = load()
    full = best(data)
    ev = data["shots"][0]["action_events"][0]
    ev.pop("position"); ev.pop("motion_vector"); ev.pop("velocity")
    c = best(data)
    assert c["continuity_score"] == pytest.approx(full["continuity_score"], abs=2) and c["confidence"] < full["confidence"]
    assert c["components"]["position"] is None and c["components"]["direction"] is None


def test_candidates_are_ranked_with_the_better_pair_first():
    data = load()
    data["shots"][0]["action_events"].append({"event_id": "w2", "action_id": "door_open", "phase": "movement",
                                              "frame": 60, "position": [0.9, 0.1], "motion_vector": [-0.2, 0.0], "velocity": 0.1})
    result = analyze(data)["transitions"][0]
    assert result["candidate_count"] == 2
    assert [c["rank"] for c in result["candidates"]] == [1, 2]
    assert result["candidates"][0]["outgoing"]["event_id"] == "w1"
    assert result["candidates"][0]["continuity_score"] > result["candidates"][1]["continuity_score"] + 20


def test_little_room_around_the_cut_is_flagged():
    data = load()
    data["shots"][1]["action_events"][0]["frame"] = 78  # 1 frame left in an 80 frame shot
    c = best(data)
    assert c["components"]["room"] < 0.1 and any("Little picture" in d for d in c["diagnostics"])
    data["analysis_options"]["min_room_s"] = 0
    assert best(data)["components"]["room"] == 1.0


def test_cutting_on_stillness_is_flagged():
    data = load()
    for shot in data["shots"]:
        shot["action_events"][0].update(phase="completion", velocity=0.0, motion_vector=[0, 0])
    c = best(data)
    assert c["metrics"]["cut_on_stillness"] and any("not a cut on action" in d for d in c["diagnostics"])
    assert c["grade"] != "strong"


def test_framing_that_barely_changes_is_flagged():
    data = load()
    for shot in data["shots"]:
        shot.update(shot_size="medium", camera_angle_deg=0)
    data["shots"][1]["camera_angle_deg"] = 10
    c = best(data)
    assert c["components"]["framing"] == pytest.approx(1 - 20 / 30 * 1, abs=0.01) and any("jump cut" in d for d in c["diagnostics"])
    data["shots"][1]["camera_angle_deg"] = 90
    assert best(data)["components"]["framing"] == 1.0


def test_intents_change_emphasis():
    data = load()
    for shot in data["shots"]:
        shot["action_events"][0].update(phase="contact")
    seamless = best(data)["continuity_score"]
    data["analysis_options"]["editorial_intent"] = "dramatic_emphasis"
    assert best(data)["continuity_score"] > seamless
    data = load()
    data["shots"][1]["action_events"][0]["phase"] = "contact"
    seamless = best(data)["continuity_score"]
    data["analysis_options"]["editorial_intent"] = "accelerated_action"
    assert best(data)["continuity_score"] > seamless


def test_subject_mismatch_and_unpaired_actions_are_listed():
    data = load()
    data["shots"][1]["action_events"][0]["subject_id"] = "other"
    data["shots"][0]["action_events"].append({"event_id": "w9", "action_id": "wave", "phase": "movement", "frame": 3})
    t = analyze(data)["transitions"][0]
    assert t["status"] == "no_corresponding_action"
    reasons = {(n["action_id"], n["reason"]) for n in t["unpaired_actions"]}
    assert ("door_open", "subject_mismatch") in reasons and ("wave", "no_matching_action") in reasons


def test_backward_phase_is_allowed_but_warned_and_far_jumps_are_not():
    data = load()
    data["shots"][0]["action_events"][0]["phase"] = "contact"
    c = best(data)
    assert c["metrics"]["phase_delta"] == -1 and any("repeat" in d for d in c["diagnostics"])
    data["shots"][0]["action_events"][0]["phase"] = "recovery"
    assert analyze(data)["transitions"][0]["candidate_count"] == 0


def test_report_carries_limits_and_schema_version():
    r = analyze(load())
    assert r["schema_version"] == "2.0" and r["video_decoding_performed"] is False and r["limitations"]
