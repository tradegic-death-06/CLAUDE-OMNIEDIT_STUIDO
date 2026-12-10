import pytest

from omniedit_perception import PerceptionError, audioviz, frames, transcript


def test_interval_sampling_uses_interval_midpoints():
    times, step = frames.plan_times(10, every=2, max_frames=72)
    assert times == [1.0, 3.0, 5.0, 7.0, 9.0] and step == 2.0


def test_interval_widens_to_respect_max_frames():
    times, step = frames.plan_times(100, every=1, max_frames=10)
    assert len(times) == 10 and step == 10.0 and times[0] == 5.0 and times[-1] == 95.0


def test_range_start_and_end_are_honoured():
    times, _ = frames.plan_times(100, every=5, max_frames=72, start=10, end=20)
    assert times == [12.5, 17.5]


def test_explicit_times_sorted_deduplicated_and_validated():
    assert frames.plan_times(10, every=2, max_frames=5, explicit=[4, 1, 4]) == ([1.0, 4.0], None)
    for bad in ([10], [-1]):
        with pytest.raises(PerceptionError, match="inside"):
            frames.plan_times(10, every=2, max_frames=5, explicit=bad)
    with pytest.raises(PerceptionError, match="limit"):
        frames.plan_times(100, every=2, max_frames=2, explicit=[1, 2, 3])


@pytest.mark.parametrize("kwargs", [{"every": 0}, {"every": -1}, {"every": float("nan")}, {"every": 1, "start": 50}])
def test_bad_sampling_arguments_are_rejected(kwargs):
    with pytest.raises(PerceptionError):
        frames.plan_times(10, max_frames=5, **kwargs)


def test_unknown_duration_is_rejected():
    with pytest.raises(PerceptionError, match="duration"):
        frames.plan_times(0, every=1, max_frames=5)


def test_srt_and_vtt_parse_and_strip_tags(tmp_path):
    srt = tmp_path / "a.srt"
    srt.write_text("1\n00:00:01,000 --> 00:00:02,500\nNamaste <i>doston</i>\n\n2\n00:01:04,000 --> 00:01:05,000\nline one\nline two\n", encoding="utf-8")
    cues = transcript.read_cues(srt)
    assert cues[0] == {"start_seconds": 1.0, "end_seconds": 2.5, "text": "Namaste doston"}
    assert cues[1]["start_seconds"] == 64.0 and cues[1]["text"] == "line one line two"
    vtt = tmp_path / "a.vtt"
    vtt.write_text("WEBVTT\n\n00:03.000 --> 00:04.500 align:start\nhello\n", encoding="utf-8")
    assert transcript.read_cues(vtt)[0]["end_seconds"] == 4.5


def test_transcript_errors(tmp_path):
    with pytest.raises(PerceptionError, match="does not exist"):
        transcript.read_cues(tmp_path / "missing.srt")
    empty = tmp_path / "e.srt"
    empty.write_text("just words\n", encoding="utf-8")
    with pytest.raises(PerceptionError, match="No subtitle cues"):
        transcript.read_cues(empty)
    binary = tmp_path / "b.srt"
    binary.write_bytes(b"\xff\xfe\x00bad")
    with pytest.raises(PerceptionError):
        transcript.read_cues(binary)


def test_cues_for_sheet_selects_overlapping_cues():
    cues = [{"start_seconds": 0, "end_seconds": 1, "text": "a"}, {"start_seconds": 5, "end_seconds": 6, "text": "b"}]
    assert [c["text"] for c in transcript.cues_for_sheet(cues, 4, 8)] == ["b"]


def test_level_jumps_ignore_near_silence_but_keep_drops_into_it():
    line = [{"time_seconds": i, "rms_dbfs": v} for i, v in enumerate([-20, -21, -30, -90, -85, -20])]
    jumps = audioviz.level_jumps(line)
    assert [(j["time_seconds"], j["delta_db"]) for j in jumps] == [(2, -9), (3, -60), (5, 65)]


def test_font_finder_returns_none_or_an_existing_file():
    font = frames.find_font()
    assert font is None or font.endswith((".ttf", ".otf"))
