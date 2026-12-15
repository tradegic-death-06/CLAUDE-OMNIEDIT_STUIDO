import json

import pytest

from conftest import ROOT, shot
from scripts.errors import InputError
from scripts.profiles import PROFILES, builtin, load_profile, validate_profile
from scripts.smash_cut_engine import analyze, validate


def two(**kw):
    return {"shots": [shot("a", 0, 2, **kw), shot("b", 2, 3)]}


@pytest.mark.parametrize("data,match", [
    ([], "JSON object"),
    ({"shots": [shot("a", 0, 1)]}, "at least two"),
    ({"shots": "x"}, "at least two"),
    ({"project": " ", "shots": [shot("a", 0, 1), shot("b", 1, 2)]}, "project"),
    ({"shots": [shot("a", 0, 1), shot("a", 1, 2)]}, "duplicate"),
    ({"shots": [shot("a", 0, 2), shot("b", 1, 3)]}, "non-overlapping"),
    ({"shots": [shot("a", 1, 1), shot("b", 2, 3)]}, "end must exceed"),
    ({"shots": [shot("a", True, 2), shot("b", 2, 3)]}, "finite number"),
    ({"shots": [shot("a", "0", 2), shot("b", 2, 3)]}, "finite number"),
    ({"shots": [shot("a", 0, float("nan")), shot("b", 2, 3)]}, "finite number"),
    ({"shots": [{"id": "", "start": 0, "end": 1}, shot("b", 1, 2)]}, "id"),
    ({"shots": [5, shot("b", 1, 2)]}, "must be an object"),
])
def test_invalid_input(data, match):
    with pytest.raises(InputError, match=match):
        validate(data)


@pytest.mark.parametrize("kw,match", [
    ({"energy": True}, "energy"), ({"energy": -1}, "energy"), ({"brightness": 1.1}, "brightness"),
    ({"visual_density": -0.1}, "visual_density"), ({"annotation_confidence": 1.1}, "annotation_confidence"),
    ({"loudness_db": "loud"}, "loudness_db"), ({"pause_before": -1}, "pause_before"),
    ({"mood": ""}, "mood"), ({"mood": 5}, "mood"), ({"emotion": "ecstatic"}, "unsupported"), ({"emotion": 3}, "unsupported"),
    ({"annotations": []}, "annotations"),
])
def test_invalid_fields(kw, match):
    with pytest.raises(InputError, match=match):
        validate(two(**kw))


def test_unknown_field_is_rejected_not_ignored():
    with pytest.raises(InputError, match="unknown field.*loudnes_db"):
        validate(two(loudnes_db=-20))


def test_text_is_normalised_and_gap_recorded():
    shots = validate({"shots": [shot("a", 0, 2, mood="  Calm "), shot("b", 3, 4, emotion="Fear")]})
    assert shots[0]["mood"] == "calm" and shots[1]["emotion"] == "fear" and shots[1]["gap_before"] == 1.0


def test_builtin_profiles_valid_and_file_matches():
    for name in PROFILES:
        p = builtin(name)
        assert abs(sum(p["weights"].values()) - 1.0) < 1e-9 and p["name"] == name
    data = json.loads((ROOT / "config" / "smash-cut-profiles.json").read_text())
    assert data["profiles"] == PROFILES
    assert load_profile(ROOT / "config" / "smash-cut-profiles.json", "trailer") == builtin("trailer")


@pytest.mark.parametrize("profile,match", [
    ([], "object"), ({"bogus": 1}, "unknown profile keys"), ({"weights": {"tonal": 1}}, "exactly"),
    ({"weights": {k: 0 for k in ("tonal", "audio", "visual", "pacing", "emotion", "narrative")}}, "sum to > 0"),
    ({"weights": {"tonal": -1, "audio": 1, "visual": 1, "pacing": 1, "emotion": 1, "narrative": 1}}, ">= 0"),
    ({"smash_cut_threshold": 101}, "<= 100"), ({"smash_cut_threshold": True}, "finite"),
    ({"timing_offsets": []}, "non-empty"), ({"timing_offsets": [11]}, "<= 10"), ({"moderate_ratio": 2}, "<= 1"),
    ({"loudness_shock_lu": -1}, ">= 0"), ({"name": 4}, "text"),
])
def test_invalid_profiles(profile, match):
    with pytest.raises(InputError, match=match):
        validate_profile(profile)


def test_profile_loading_errors(tmp_path):
    with pytest.raises(InputError, match="cannot read"):
        load_profile(tmp_path / "none.json", "x")
    f = tmp_path / "p.json"; f.write_text('{"profiles": {}}')
    with pytest.raises(InputError, match="not found"):
        load_profile(f, "balanced")
    with pytest.raises(InputError, match="unknown profile"):
        builtin("epic")


def test_profile_changes_verdict_not_just_label(pair):
    strict = analyze(pair, {"smash_cut_threshold": 99})["transitions"][0]["verdict"]
    lenient = analyze(pair, {"smash_cut_threshold": 10})["transitions"][0]["verdict"]
    assert strict == "moderate_candidate" and lenient == "strong_candidate"


def test_all_shot_errors_are_reported_together():
    with pytest.raises(InputError) as e:
        validate({"shots": [shot("x", 0, 1, energy=-1), shot("y", 1, 2, bogus=1), shot("a", 2, 3), shot("a", 3, 4), shot("d", 2.5, 5)]})
    msg = str(e.value)
    assert "energy" in msg and "bogus" in msg and "duplicate" in msg and "non-overlapping" in msg


def test_error_list_is_capped():
    shots = [shot(f"s{i}", i, i + 1, energy=-1) for i in range(40)]
    with pytest.raises(InputError, match=r"and 20 more"):
        validate({"shots": shots})
