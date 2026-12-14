import copy

import pytest

from scripts.match_engine import analyze_sequence
from scripts.profiles import DEFAULT_SETTINGS, resolve_settings
from scripts.validation import validate_sequence


def errs(value):
    return validate_sequence(value)


def test_valid_sequence_has_no_errors(pair):
    assert errs(pair()) == []


@pytest.mark.parametrize("edit,fragment", [
    (lambda d: d.update(title=""), "title"), (lambda d: d.update(extra=1), "unknown top-level key"),
    (lambda d: d.update(frame_rate=0), "frame_rate"), (lambda d: d.update(frame_rate=True), "frame_rate"),
    (lambda d: d.update(context=4), "context"), (lambda d: d.update(shots=d["shots"][:1]), "at least two"),
    (lambda d: d["shots"][1].update(id="a"), "duplicate shot id"),
    (lambda d: d["shots"][0].update(bogus=1), "unknown key bogus"),
    (lambda d: d["shots"][0].update(time_seconds=-1), "time_seconds"),
    (lambda d: d["shots"][0].update(time_seconds=9), "ordered"),
    (lambda d: d["shots"][0].update(intentional_contrast="yes"), "intentional_contrast"),
    (lambda d: d["shots"][0].update(features=[]), "features must be object"),
    (lambda d: d["shots"][0]["features"].update(bogus=1), "unknown key bogus"),
    (lambda d: d["shots"][0]["features"].update(center=[0.5]), "center"),
    (lambda d: d["shots"][0]["features"].update(center=[1.5, 0.5]), "center"),
    (lambda d: d["shots"][0]["features"].update(scale=1.5), "scale"),
    (lambda d: d["shots"][0]["features"].update(scale=True), "scale"),
    (lambda d: d["shots"][0]["features"].update(action_phase=-0.1), "action_phase"),
    (lambda d: d["shots"][0]["features"].update(motion_vector=[1]), "motion_vector"),
    (lambda d: d["shots"][0]["features"].update(motion_vector=[1, float("inf")]), "motion_vector"),
    (lambda d: d["shots"][0]["features"].update(shape_tags=[""]), "shape_tags"),
    (lambda d: d["shots"][0]["features"].update(subject_ids="x"), "subject_ids"),
    (lambda d: d["shots"][0]["features"].update(composition={"a": 2}), "composition"),
    (lambda d: d["shots"][0]["features"].update(composition={"a": "x"}), "composition"),
    (lambda d: d["shots"][0]["features"].update(dominant_colours=["red"]), "#RRGGBB"),
    (lambda d: d["shots"][0]["features"].update(framing=""), "framing"),
])
def test_validation_reports_the_problem(pair, edit, fragment):
    data = pair()
    edit(data)
    assert any(fragment in e for e in errs(data))


def test_all_errors_are_collected_not_just_the_first(pair):
    data = pair()
    data["title"] = ""
    data["shots"][0]["features"]["scale"] = 5
    data["shots"][1]["features"]["center"] = [9, 9]
    assert len(errs(data)) == 3
    with pytest.raises(ValueError) as caught:
        analyze_sequence(data)
    assert str(caught.value).count(";") == 2


def test_non_object_input():
    assert errs([]) == ["input must be a JSON object"]


def test_composition_non_numeric_no_longer_crashes_with_a_type_error(pair):
    data = pair()
    data["shots"][0]["features"]["composition"] = {"balance": "high"}
    with pytest.raises(ValueError):
        analyze_sequence(data)


def test_default_settings_are_valid_and_independent():
    a = resolve_settings(None)
    a["profiles"]["balanced"]["weights"]["graphic"] = 99
    assert resolve_settings(None)["profiles"]["balanced"]["weights"]["graphic"] == 1


def test_bundled_config_equals_builtin_defaults():
    import json
    from pathlib import Path
    config = json.loads((Path(__file__).resolve().parents[1] / "config" / "match-cut-profiles.json").read_text())
    assert config == DEFAULT_SETTINGS


def test_custom_profile_merges_without_losing_builtin_ones(pair):
    settings = {"profiles": {"mine": {"weights": {"graphic": 1}}}}
    assert analyze_sequence(pair(), settings, "mine")["profile"] == "mine"
    assert analyze_sequence(pair(), settings, "balanced")["profile"] == "balanced"


@pytest.mark.parametrize("settings,fragment", [
    ([], "must be an object"), ({"nope": 1}, "unknown settings keys"), ({"defaults": {"typo": 1}}, "unknown default"),
    ({"defaults": {"weak_threshold": 2}}, "between 0 and 1"), ({"defaults": {"weak_threshold": True}}, "non-negative"),
    ({"defaults": {"weak_threshold": 0.9, "strong_threshold": 0.5}}, "below strong"),
    ({"profiles": []}, "must be an object"),
    ({"profiles": {"x": {"weights": {"graphic": -1}}}}, "invalid profile weights"),
    ({"profiles": {"x": {"weights": {"nope": 1}}}}, "invalid profile weights"),
    ({"profiles": {"x": {"weights": {"graphic": 0}}}}, "invalid profile weights"),
    ({"profiles": {"x": {"weights": {"graphic": 1}, "critical": ["nope"]}}}, "critical"),
    ({"profiles": {"x": {"weights": {"graphic": 1}, "typo": 1}}}, "only weights and critical"),
])
def test_invalid_settings_are_rejected(settings, fragment):
    with pytest.raises(ValueError, match=fragment):
        resolve_settings(settings)


def test_unknown_profile(pair):
    with pytest.raises(ValueError, match="unknown profile"):
        analyze_sequence(pair(), None, "nope")
