import pytest

from conftest import astream, item, meta, vstream
from core_editing.checks import check_consistency, check_file, validate
from core_editing.profiles import DEFAULTS, load_preset, validate_profile


def codes(findings): return [f.code for f in findings]
def run(it, **profile): return codes(check_file(it, validate_profile(profile)))


def clip(video=None, audio=None, **kw):
    return item(probe=meta(video if video is not None else vstream(), audio if audio is not None else astream(), **kw))


def test_clean_clip_has_no_findings():
    assert run(clip()) == []


def test_empty_file_is_error_before_probe():
    assert codes(check_file(item(size=0), DEFAULTS)) == ["EMPTY_FILE"]


def test_probe_failure_and_missing():
    assert codes(check_file(item(probe_error="boom"), DEFAULTS)) == ["PROBE_FAILED"]
    assert codes(check_file(item(), DEFAULTS)) == ["PROBE_MISSING"]
    assert codes(check_file(item(), DEFAULTS, probed=False)) == []


def test_no_streams_and_missing_stream_kinds():
    assert codes(check_file(item(probe={"format": {"duration": "3"}, "streams": []}), DEFAULTS)) == ["NO_STREAMS"]
    assert "VIDEO_STREAM_MISSING" in run(item(probe=meta(None, astream())))
    assert "AUDIO_STREAM_MISSING" in run(item("a.wav", "audio", probe=meta(vstream(), None)))


def test_unparsable_duration_is_reported_not_swallowed():
    assert "DURATION_UNAVAILABLE" in run(clip(duration="N/A"))
    assert "INVALID_DURATION" in run(clip(duration="-1"))


def test_duration_limits():
    assert "SHORT_DURATION" in run(clip(duration="0.01"))
    assert "LONG_DURATION" in run(clip(duration="100"), maximum_duration_seconds=50)
    assert "LONG_DURATION" not in run(clip(duration="100"))


def test_dimensions_and_frame_rate():
    c = run(clip(vstream(width=1280, height=720, avg_frame_rate="30/1", r_frame_rate="30/1")),
            expected_width=1920, expected_height=1080, expected_frame_rate=25)
    assert {"WIDTH_MISMATCH", "HEIGHT_MISMATCH", "FRAME_RATE_MISMATCH"} <= set(c)
    assert "FRAME_RATE_MISMATCH" not in run(clip(vstream(avg_frame_rate="30000/1001", r_frame_rate="30000/1001")), expected_frame_rate=29.97, frame_rate_tolerance=0.01)


def test_frame_rate_unavailable():
    assert "FRAME_RATE_UNAVAILABLE" in run(clip(vstream(avg_frame_rate="0/0", r_frame_rate="0/0")), expected_frame_rate=25)


def test_variable_frame_rate_severity_follows_profile():
    v = vstream(avg_frame_rate="29/1", r_frame_rate="30/1")
    f = check_file(clip(v), validate_profile({}))
    assert [x.severity for x in f if x.code == "VARIABLE_FRAME_RATE"] == ["info"]
    f = check_file(clip(v), validate_profile({"allow_variable_frame_rate": False}))
    assert [x.severity for x in f if x.code == "VARIABLE_FRAME_RATE"] == ["warning"]


def test_interlaced_rotation_sar_odd_dimensions():
    c = run(clip(vstream(field_order="tt", sample_aspect_ratio="4:3", width=1919, side_data_list=[{"rotation": 90}])),
            allow_interlaced=False, require_square_pixels=True, allow_rotation_metadata=False)
    assert {"INTERLACED", "NON_SQUARE_PIXELS", "ODD_DIMENSIONS", "ROTATION_METADATA"} <= set(c)
    sev = {f.code: f.severity for f in check_file(clip(vstream(field_order="tt", sample_aspect_ratio="4:3", side_data_list=[{"rotation": 90}])), validate_profile({}))}
    assert set(sev.values()) == {"info"}


def test_codec_pixfmt_colour_rules():
    c = run(clip(vstream(codec_name="prores", pix_fmt="yuv422p10le", color_space="unknown", color_range=None)),
            allowed_codecs=["h264"], allowed_pixel_formats=["yuv420p"], require_color_metadata=True)
    assert {"CODEC_NOT_ALLOWED", "PIXEL_FORMAT_NOT_ALLOWED", "COLOR_METADATA_MISSING"} <= set(c)


def test_audio_rules():
    assert "AUDIO_MISSING" in run(item(probe=meta(vstream(), None)), require_audio=True)
    assert "AUDIO_MISSING" not in run(item(probe=meta(vstream(), None)))
    c = run(clip(audio=astream(sample_rate="44100", codec_name="mp3")), expected_sample_rate=48000, allowed_audio_codecs=["aac"])
    assert {"SAMPLE_RATE_MISMATCH", "AUDIO_CODEC_NOT_ALLOWED"} <= set(c)


def test_multiple_video_streams_info():
    assert "MULTIPLE_VIDEO_STREAMS" in run(item(probe=meta(vstream(), astream(), extra=[vstream()])))


def test_consistency_mixed_rates_resolutions_samplerates():
    a = item("a.mp4", probe=meta(vstream(), astream()))
    b = item("b.mp4", probe=meta(vstream(width=1280, height=720, avg_frame_rate="30/1", r_frame_rate="30/1"), astream(sample_rate="44100"), duration="5"))
    c = codes(check_consistency([a, b]))
    assert set(c) == {"MIXED_FRAME_RATES", "MIXED_SAMPLE_RATES", "MIXED_RESOLUTIONS"}


def test_consistency_quiet_when_uniform_and_duplicate_detected():
    a = item("a.mp4", probe=meta(vstream(), astream()))
    b = item("b.mp4", probe=meta(vstream(), astream()))
    assert codes(check_consistency([a, b])) == ["POSSIBLE_DUPLICATE_FILE"]
    b["size_bytes"] = 101
    assert check_consistency([a, b]) == []


def test_validate_sorts_errors_first_and_accepts_dict_profile():
    data = {"files": [item("z.mp4", probe=meta(vstream(width=1), astream())), item("a.mp4", size=0)]}
    f = validate(data, {"expected_width": 1920})
    assert f[0].severity == "error" and f[0].code == "EMPTY_FILE"
    assert "WIDTH_MISMATCH" in codes(f)


def test_validate_rejects_bad_profile():
    with pytest.raises(ValueError):
        validate({"files": []}, {"expected_width": "x"})


def test_web_preset_flags_typical_phone_clip():
    p = load_preset("web-1080p")
    v = vstream(width=3840, height=2160, codec_name="prores", avg_frame_rate="29/1", r_frame_rate="30/1", color_space=None)
    c = codes(check_file(item(probe=meta(v, None)), p))
    assert {"WIDTH_MISMATCH", "CODEC_NOT_ALLOWED", "VARIABLE_FRAME_RATE", "AUDIO_MISSING", "COLOR_METADATA_MISSING"} <= set(c)
