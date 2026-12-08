from __future__ import annotations

import builtins
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import validate

from media.measure_cuts import measure_cuts

ROOT = Path(__file__).resolve().parents[2]
FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
pytestmark = pytest.mark.skipif(not FFMPEG or not FFPROBE, reason="FFmpeg/FFprobe not installed")


def _make_video(path: Path, audio_filter: str | None) -> Path:
    command = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
               "-f", "lavfi", "-i", "color=c=black:s=160x90:r=25:d=4"]
    if audio_filter is not None:
        command += ["-f", "lavfi", "-i", audio_filter]
    command += ["-map", "0:v:0"]
    if audio_filter is not None:
        command += ["-map", "1:a:0", "-c:a", "pcm_s16le"]
    command += ["-c:v", "ffv1", "-t", "4", str(path)]
    subprocess.run(command, check=True, capture_output=True)
    return path


def _cuts_file(path: Path, time: float = 2.0) -> Path:
    cuts = path.with_suffix(".cuts.json")
    cuts.write_text(json.dumps({"cuts": [{"id": "c1", "time": time}]}), encoding="utf-8")
    return cuts


@pytest.fixture
def silent_gap_video(tmp_path: Path) -> Path:
    # Exactly 0.4 s of silence centered on the 2.0 s cut.
    return _make_video(
        tmp_path / "gap.mkv",
        "aevalsrc=if(between(t\\,1.8\\,2.2)\\,0\\,0.1*sin(2*PI*440*t)):s=48000:d=4",
    )


@pytest.fixture
def stepped_video(tmp_path: Path) -> Path:
    # Sine amplitudes correspond to -30 and -6 dBFS peak: a 24 dB step.
    return _make_video(
        tmp_path / "step.mkv",
        "aevalsrc=if(lt(t\\,2)\\,0.0316228*sin(2*PI*440*t)\\,0.501187*sin(2*PI*440*t)):s=48000:d=4",
    )


def test_silent_gap_reports_pause_and_valid_schema(silent_gap_video: Path, tmp_path: Path) -> None:
    cuts = _cuts_file(tmp_path / "input", 2.0)
    result = measure_cuts(silent_gap_video, cuts, window=0.25, tone_window=0.5)
    schema = json.loads((ROOT / "media" / "schemas" / "measure-cuts.schema.json").read_text())
    validate(result, schema)
    # 20 ms blocks quantize the expected 0.2 s silence on each side to within 0.04 s.
    assert result["cuts"][0]["tail"]["silence_s"] == pytest.approx(0.2, abs=0.04)
    assert result["cuts"][0]["head"]["silence_s"] == pytest.approx(0.2, abs=0.04)
    assert result["cuts"][0]["tail"]["state"] == "pause"
    assert result["cuts"][0]["head"]["state"] == "pause"


def test_level_step_measures_both_sides(stepped_video: Path, tmp_path: Path) -> None:
    cuts = _cuts_file(tmp_path / "step-input", 2.0)
    result = measure_cuts(stepped_video, cuts, window=0.25, tone_window=0.5)
    tail = result["cuts"][0]["tail"]["level_db"]
    head = result["cuts"][0]["head"]["level_db"]
    # PCM sine RMS is 3.01 dB below peak; compare the two sides, not absolute calibration.
    assert (head - tail) == pytest.approx(24.0, abs=0.5)


def test_video_without_audio_keeps_video_and_null_audio(tmp_path: Path) -> None:
    video_only = _make_video(tmp_path / "video-only.mkv", None)
    result = measure_cuts(video_only, _cuts_file(tmp_path / "no-audio"), window=0.25)
    assert result["frame"]["width"] == 160
    assert result["cuts"][0]["tail"]["level_db"] is None
    assert result["cuts"][0]["head"]["subject"] is None
    assert any("No audio stream" in warning for warning in result["warnings"])


def test_missing_opencv_returns_null_subjects(monkeypatch: pytest.MonkeyPatch,
                                               silent_gap_video: Path, tmp_path: Path) -> None:
    real_import = builtins.__import__

    def without_cv2(name, *args, **kwargs):
        if name == "cv2":
            raise ImportError("simulated missing OpenCV")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", without_cv2)
    result = measure_cuts(silent_gap_video, _cuts_file(tmp_path / "no-cv2"),
                          window=0.25, tone_window=0.5)
    assert result["cuts"][0]["tail"]["subject"] is None
    assert result["cuts"][0]["head"]["subject"] is None
    assert any("OpenCV unavailable" in warning for warning in result["warnings"])


@pytest.mark.parametrize("payload, message", [
    ({"cuts": [{"id": "a", "time": 1.0}, {"id": "b", "time": 1.0}]}, "strictly increasing"),
    ({"cuts": [{"id": "a", "time": 1.0}, {"id": "a", "time": 2.0}]}, "Duplicate cut id"),
    ({"cuts": [{"id": "a", "time": 0.1}]}, "at least"),
    ({"cuts": [{"id": "a", "time": 3.9}]}, "at least"),
    ({"cuts": [{"id": "a", "time": 2.0, "extra": True}]}, "only 'id' and 'time'"),
    ({"cuts": [{"id": "a", "time": 1.0}], "extra": 1}, "only the 'cuts' key"),
])
def test_bad_cuts_json_is_rejected(tmp_path: Path, silent_gap_video: Path,
                                   payload: dict, message: str) -> None:
    cuts = tmp_path / "bad.json"
    cuts.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        measure_cuts(silent_gap_video, cuts, window=0.25)


def test_cli_refuses_output_equal_to_video(silent_gap_video: Path, tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "media.cli", "measure-cuts", str(silent_gap_video),
         "--cuts", str(_cuts_file(tmp_path / "overwrite")), "--output", str(silent_gap_video)],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 2
    assert "must not overwrite the source video" in result.stderr

 
def test_cli_bad_cuts_returns_exit_code_two(silent_gap_video: Path, tmp_path: Path) -> None:
    bad = tmp_path / "bad-cli.json"
    bad.write_text(json.dumps({"cuts": [{"id": "late", "time": 3.9}]}), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "media.cli", "measure-cuts", str(silent_gap_video),
         "--cuts", str(bad), "--output", str(tmp_path / "never-written.json")],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 2
    assert "at least" in result.stderr
    assert not (tmp_path / "never-written.json").exists()
