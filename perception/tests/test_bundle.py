import json
import subprocess
from pathlib import Path

import pytest

from conftest import FFPROBE, needs_ffmpeg
from omniedit_perception import PerceptionError, perceive, reading_guide
from omniedit_perception.cli import main

pytestmark = needs_ffmpeg
SCHEMA = Path(__file__).resolve().parents[1] / "src" / "omniedit_perception" / "schemas" / "perception.schema.json"


def image_size(path):
    out = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout.strip()
    return tuple(int(x) for x in out.split(","))


def test_full_bundle_has_pictures_numbers_and_valid_schema(clip, tmp_path):
    jsonschema = pytest.importorskip("jsonschema")
    out = tmp_path / "bundle"
    report = perceive(clip, out, every=1, cols=3, rows=2, width=160)
    jsonschema.validate(report, json.loads(SCHEMA.read_text()))
    assert json.loads((out / "perception.json").read_text()) == report
    assert (out / "PERCEPTION.md").read_text().startswith("# How to read this bundle")
    frames = report["frames"]
    assert frames["frame_count"] == 6 and [s["file"] for s in frames["sheets"]] == ["sheets/sheet_001.jpg"]
    assert [c["time_seconds"] for c in frames["sheets"][0]["cells"]] == [0.5, 1.5, 2.5, 3.5, 4.5, 5.5]
    assert image_size(out / "sheets" / "sheet_001.jpg") == (3 * 162 + 2, 2 * 90 + 2 * 2 + 2)
    assert all((out / name).is_file() for name in ("audio/waveform.png", "audio/spectrogram_001.png"))


def test_loudness_and_level_jump_are_measured(clip, tmp_path):
    audio = perceive(clip, tmp_path / "b", include_frames=False)["audio"]
    assert audio["loudness"]["integrated_lufs"] is not None
    assert [p["time_seconds"] for p in audio["level_timeline"]] == [0.0, 1.0, 2.0, 3.0, 4.0, 5.0]
    jump = audio["level_jumps"]
    assert len(jump) == 1 and jump[0]["time_seconds"] == pytest.approx(3.0) and -34 < jump[0]["delta_db"] < -26
    assert audio["clipped_sample_ratio"] == 0


def test_sheets_split_when_a_sheet_is_full(clip, tmp_path):
    report = perceive(clip, tmp_path / "b", every=1, cols=2, rows=1, width=96, include_audio=False)
    sheets = report["frames"]["sheets"]
    assert len(sheets) == 3 and [len(s["cells"]) for s in sheets] == [2, 2, 2]
    assert sheets[1]["cells"][0]["time_seconds"] == 2.5 and sheets[1]["start_seconds"] == 2.5


def test_scene_cut_frame_is_added_just_after_the_cut(clip, tmp_path):
    report = perceive(clip, tmp_path / "b", every=2, use_scenes=True, include_audio=False)
    cells = [c for s in report["frames"]["sheets"] for c in s["cells"]]
    scene = [c for c in cells if c["reason"] == "scene_start"]
    assert len(scene) == 1 and scene[0]["time_seconds"] == pytest.approx(3.1, abs=0.2)
    assert report["scene_cuts"]


def test_explicit_times_and_subtitles_attach_to_sheets(clip, tmp_path):
    srt = tmp_path / "s.srt"
    srt.write_text("1\n00:00:01,000 --> 00:00:02,000\nhello\n", encoding="utf-8")
    report = perceive(clip, tmp_path / "b", explicit_times=[1.5, 4.0], transcript_path=srt, include_audio=False)
    sheet = report["frames"]["sheets"][0]
    assert [c["reason"] for c in sheet["cells"]] == ["requested", "requested"]
    assert sheet["subtitles"][0]["text"] == "hello" and report["subtitles"]["cue_count"] == 1
    assert report["frames"]["effective_every_seconds"] is None


def test_video_without_audio_and_audio_without_video_degrade_with_warnings(silent_clip, audio_only, tmp_path):
    silent = perceive(silent_clip, tmp_path / "a")
    assert "audio" not in silent and any("No audio stream" in w for w in silent["warnings"])
    tone = perceive(audio_only, tmp_path / "b")
    assert "frames" not in tone and tone["audio"]["available"] and any("No video stream" in w for w in tone["warnings"])


def test_output_folder_safety(clip, tmp_path):
    out = tmp_path / "bundle"
    perceive(clip, out, include_audio=False)
    with pytest.raises(PerceptionError, match="not empty"):
        perceive(clip, out, include_audio=False)
    (out / "keep.txt").write_text("mine")
    perceive(clip, out, include_audio=False, overwrite=True)
    assert (out / "keep.txt").read_text() == "mine" and (out / "perception.json").is_file()
    file_path = tmp_path / "afile"
    file_path.write_text("x")
    with pytest.raises(PerceptionError, match="not a directory"):
        perceive(clip, file_path)
    with pytest.raises(PerceptionError, match="separate folder"):
        perceive(clip, clip.parent)


@pytest.mark.parametrize("kwargs", [{"cols": 0}, {"rows": 13}, {"width": 10}, {"max_frames": 0}, {"max_frames": 500}])
def test_bad_options_are_rejected_before_any_work(clip, tmp_path, kwargs):
    with pytest.raises(PerceptionError):
        perceive(clip, tmp_path / "b", **kwargs)
    assert not (tmp_path / "b").exists()


def test_missing_input_is_a_media_error(tmp_path):
    from media.errors import MediaError
    with pytest.raises(MediaError):
        perceive(tmp_path / "nope.mp4", tmp_path / "b")


def test_reading_guide_lists_every_sheet_and_the_limits(clip, tmp_path):
    report = perceive(clip, tmp_path / "b", every=1, cols=2, rows=1, width=96)
    text = reading_guide(report)
    assert text.count("sheets/sheet_00") == 3 and "audio/waveform.png" in text and "## Limits" in text


def test_cli_success_and_errors(clip, tmp_path, capsys):
    out = tmp_path / "o"
    assert main([str(clip), "-o", str(out), "--no-audio", "--at", "1,2"]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["sheets"] == ["sheets/sheet_001.jpg"] and summary["audio"] is False
    assert main([str(clip), "-o", str(out)]) == 2
    assert "not empty" in capsys.readouterr().err
    assert main([str(tmp_path / "missing.mp4"), "-o", str(tmp_path / "x")]) == 2
    assert main([str(clip), "-o", str(tmp_path / "y"), "--at", "abc"]) == 2
