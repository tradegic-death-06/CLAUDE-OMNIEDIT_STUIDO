import json

import pytest

from conftest import astream, meta, vstream
from core_editing.probe import summarise
from core_editing.profiles import DEFAULTS, ProfileError, load_preset, load_profile, validate_profile


@pytest.mark.parametrize("raw,match", [
    ([], "JSON object"),
    ({"expected_widht": 1920}, "unknown profile key"),
    ({"expected_width": True}, "must be a number"),
    ({"expected_width": "1920"}, "must be a number"),
    ({"expected_width": 1920.5}, "whole number"),
    ({"expected_width": 0}, "between"),
    ({"expected_frame_rate": float("nan")}, "must be a number"),
    ({"require_audio": 1}, "true or false"),
    ({"allowed_codecs": "h264"}, "list of strings"),
    ({"allowed_codecs": []}, "list of strings"),
    ({"minimum_duration_seconds": 10, "maximum_duration_seconds": 5}, "must not exceed"),
    ({"profile_name": ""}, "non-empty"),
])
def test_invalid_profiles_rejected(raw, match):
    with pytest.raises(ProfileError, match=match):
        validate_profile(raw)


def test_valid_profile_normalised():
    p = validate_profile({"allowed_codecs": ["H264", "h264", "HEVC"], "expected_width": 1920, "expected_frame_rate": 25})
    assert p["allowed_codecs"] == ["h264", "hevc"] and p["expected_width"] == 1920 and p["expected_frame_rate"] == 25.0


def test_null_disables_limit():
    assert validate_profile({"maximum_duration_seconds": None})["maximum_duration_seconds"] is None


def test_default_profile_file_valid(tmp_path):
    root = __import__("pathlib").Path(__file__).resolve().parents[1]
    assert load_profile(root / "config" / "default_profile.json") == DEFAULTS
    assert load_profile(None) == DEFAULTS


def test_load_profile_errors(tmp_path):
    with pytest.raises(ProfileError, match="cannot load"):
        load_profile(tmp_path / "missing.json")
    bad = tmp_path / "b.json"; bad.write_text("{")
    with pytest.raises(ProfileError):
        load_profile(bad)


def test_presets():
    assert load_preset("web-1080p")["expected_width"] == 1920
    assert load_preset("vertical-1080x1920")["expected_height"] == 1920
    with pytest.raises(ProfileError, match="unknown preset"):
        load_preset("imax")


def test_summarise_video_audio():
    s = summarise(meta(vstream(), astream()))
    assert s["video"]["width"] == 1920 and s["video"]["avg_fps"] == 25 and s["audio"]["sample_rate"] == 48000
    assert s["duration"] == 4.0 and s["video_streams"] == 1 and s["audio_streams"] == 1


def test_summarise_handles_garbage():
    s = summarise({"format": {"duration": "N/A"}, "streams": [vstream(avg_frame_rate="0/0", r_frame_rate="abc"), "junk"]})
    assert s["duration"] is None and s["video"]["avg_fps"] is None and s["video"]["nominal_fps"] is None


def test_summarise_ignores_cover_art():
    s = summarise({"format": {}, "streams": [vstream(disposition={"attached_pic": 1}), astream()]})
    assert s["video"] is None


def test_rotation_and_bit_depth():
    s = summarise(meta(vstream(side_data_list=[{"rotation": -90}], pix_fmt="yuv420p10le")))
    assert s["video"]["rotation"] == -90 and s["video"]["bit_depth"] == 10
    s = summarise(meta(vstream(tags={"rotate": "90"})))
    assert s["video"]["rotation"] == 90 and s["video"]["bit_depth"] == 8


def test_presets_file_equals_embedded_presets(tmp_path):
    from conftest import ROOT_DIR
    from core_editing.profiles import PRESETS
    data = json.loads((ROOT_DIR / "config" / "presets.json").read_text())
    assert data["presets"] == PRESETS
    assert load_preset("web-1080p", ROOT_DIR / "config" / "presets.json") == load_preset("web-1080p")
    bad = tmp_path / "x.json"; bad.write_text("{")
    with pytest.raises(ProfileError, match="cannot load presets"):
        load_preset("web-1080p", bad)
