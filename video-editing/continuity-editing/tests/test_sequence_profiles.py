import json
from pathlib import Path

import pytest

from continuity_editing import InputError, analyze, default_profile, load_profile, validate_profile
from continuity_editing.profiles import WEIGHT_KEYS
from conftest import request, shot

CONFIG = Path(__file__).resolve().parents[1] / "config" / "continuity-profiles.json"


def crossing(sid, start, side, scene="s"):
    return shot(sid, start, start + 2, scene_id=scene, axis_side=side, shot_size="medium",
                screen_direction={"head": "left" if side == "A" else "right",
                                  "tail": "left" if side == "A" else "right"})


def test_repeated_axis_crossing_and_unstable_scene_are_reported():
    report = analyze(request(crossing("a", 0, "A"), crossing("b", 2, "B"), crossing("c", 4, "A"),
                             crossing("d", 6, "B")))
    codes = {f["code"] for f in report["scenes"]["findings"]}
    assert {"repeated_axis_crossing", "scene_continuity_unstable"} <= codes
    assert report["scenes"]["scenes"][0]["axis_flips"] == 3


def test_missing_establishing_shot_is_info_for_longer_scenes_only():
    close = [shot(f"c{i}", i * 2, i * 2 + 2, shot_size="close") for i in range(3)]
    finding = [f for f in analyze(request(*close))["scenes"]["findings"] if f["code"] == "no_establishing_shot"]
    assert finding and finding[0]["severity"] == "info"
    short = analyze(request(*close[:2]))["scenes"]["findings"]
    assert not [f for f in short if f["code"] == "no_establishing_shot"]
    wide = [shot("w", 0, 2, shot_size="wide")] + close[1:]
    assert not [f for f in analyze(request(*wide))["scenes"]["findings"] if f["code"] == "no_establishing_shot"]


def test_default_profile_is_valid_and_independent():
    a, b = default_profile(), default_profile()
    a["weights"]["axis"] = 0
    assert b["weights"]["axis"] == 0.18 and set(a["weights"]) == set(WEIGHT_KEYS)
    assert validate_profile(None) == b


def test_bundled_dialogue_profile_equals_builtin_default():
    assert load_profile(CONFIG, "dialogue_scene") == default_profile()


@pytest.mark.parametrize("name", ["dialogue_scene", "action_sequence", "loose_documentary"])
def test_every_bundled_profile_loads(name):
    assert load_profile(CONFIG, name)["name"] == name


@pytest.mark.parametrize("bad,fragment", [
    ({"nope": 1}, "unknown keys"),
    ({"thresholds": {"clean_below": 60}}, "clean_below < treat_at"),
    ({"thresholds": {"typo": 1}}, "unknown keys"),
    ({"rules": {"angle_rule_deg": 0}}, "angle_rule_deg"),
    ({"rules": {"angle_rule_deg": True}}, "finite number"),
    ({"rules": {"phase_tolerance": 0.5}}, "must not exceed"),
    ({"weights": {"axis": 1}}, "exactly"),
    ({"weights": {k: 0 for k in WEIGHT_KEYS}}, "more than 0"),
    ({"sound": {"crossfade_ms": 900}}, "must not exceed"),
    ({"name": ""}, "non-empty"),
    ("text", "must be an object"),
])
def test_bad_profiles_are_rejected(bad, fragment):
    with pytest.raises(InputError, match=fragment):
        validate_profile(bad)


def test_profile_changes_the_verdict():
    a = shot("a", 0, 4, lighting={"color_temp_k": 5600})
    b = shot("b", 4, 8, lighting={"color_temp_k": 4600})
    strict = analyze(request(a, b))["transitions"][0]["components"]["lighting"]
    loose = analyze(request(a, b), load_profile(CONFIG, "loose_documentary"))["transitions"][0]["components"]["lighting"]
    assert strict > loose


def test_load_profile_errors(tmp_path):
    with pytest.raises(InputError, match="not found"):
        load_profile(CONFIG, "nope")
    bad = tmp_path / "p.json"
    bad.write_text("{oops")
    with pytest.raises(InputError, match="cannot read"):
        load_profile(bad, "x")
    bad.write_text(json.dumps({"profiles": {"x": {"weights": {"axis": 1}}}}))
    with pytest.raises(InputError):
        load_profile(bad, "x")
