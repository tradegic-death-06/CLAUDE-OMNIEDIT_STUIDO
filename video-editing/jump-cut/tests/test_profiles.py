import json
from pathlib import Path

import pytest

from jump_cut import InputError, default_profile, load_profile, validate_profile

CONFIG = Path(__file__).resolve().parents[1] / "config" / "jump-cut-profiles.json"


def test_default_profile_validates_and_is_independent():
    p = default_profile()
    p["weights"]["visual_pop"] = 9
    assert default_profile()["weights"]["visual_pop"] == 0.30
    assert validate_profile(None)["name"] == "talking_head"


def test_bundled_talking_head_equals_builtin_default():
    config = json.loads(CONFIG.read_text())["profiles"]["talking_head"]
    assert validate_profile({**config, "name": "talking_head"}) == default_profile()


@pytest.mark.parametrize("name", ["talking_head", "interview", "vlog_fast", "stylistic"])
def test_every_bundled_profile_loads(name):
    assert load_profile(CONFIG, name)["name"] == name


def test_unknown_profile_name_is_an_error():
    with pytest.raises(InputError, match="not found"):
        load_profile(CONFIG, "nonexistent")


@pytest.mark.parametrize("patch,message", [
    ({"thresholds": {"clean_below": 60}}, "clean_below < treat_at"),
    ({"thresholds": {"treat_at": 90}}, "clean_below < treat_at"),
    ({"pause": {"min_s": 1.0}}, "min_s <= target_s"),
    ({"weights": {"visual_pop": 1}}, "exactly"),
    ({"visual": {"unknown": 1}}, "unknown keys"),
    ({"visual": {"min_scale_change": 0}}, "min_scale_change"),
    ({"mystery": {}}, "unknown keys"),
    ({"punch_in_steps": [1.2, 1.1]}, "ascending"),
    ({"punch_in_steps": []}, "punch_in_steps"),
    ({"punch_in_steps": [1.0]}, "punch_in_steps"),
])
def test_invalid_profiles_are_rejected(patch, message):
    with pytest.raises(InputError, match=message):
        validate_profile(patch)


def test_weights_must_not_all_be_zero():
    zero = {k: 0 for k in default_profile()["weights"]}
    with pytest.raises(InputError, match="sum"):
        validate_profile({"weights": zero})


def test_unreadable_catalogue_is_an_input_error(tmp_path):
    bad = tmp_path / "p.json"
    bad.write_text("{not json")
    with pytest.raises(InputError, match="cannot read"):
        load_profile(bad, "talking_head")
