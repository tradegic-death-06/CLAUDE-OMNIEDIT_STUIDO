from __future__ import annotations

import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest

from omniedit_render.cli import main
from omniedit_render.evidence import create_evidence_report


FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
pytestmark = pytest.mark.skipif(not FFMPEG or not FFPROBE, reason="FFmpeg/FFprobe required")


def make_av_media(path: Path, duration: float = 4.0) -> Path:
    subprocess.run([
        FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", f"testsrc2=size=320x180:rate=25:duration={duration}",
        "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={duration}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path),
    ], check=True)
    return path



def make_silence_fixture(path: Path) -> Path:
    subprocess.run([
        FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25:duration=6",
        "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=6",
        "-af", "volume=enable='lt(t,1)+between(t,2,3)+gte(t,4)':volume=0",
        "-c:v", "libx264", "-c:a", "aac", "-shortest", str(path),
    ], check=True)
    return path


def make_video_only(path: Path, duration: float = 2.0) -> Path:
    subprocess.run([
        FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", f"testsrc2=size=320x180:rate=25:duration={duration}",
        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path),
    ], check=True)
    return path


def test_evidence_cli_writes_json_markdown_loudness_and_contact_sheet(tmp_path, capsys):
    source = make_av_media(tmp_path / "render.mp4")
    output_dir = tmp_path / "evidence"
    result = main([
        "evidence", str(source), "--output-dir", str(output_dir),
        "--samples", "16", "--columns", "4",
    ])
    assert result == 0
    stdout = json.loads(capsys.readouterr().out)
    report_path = output_dir / "verification.json"
    markdown_path = output_dir / "verification.md"
    contact_sheet = output_dir / "frame-contact-sheet.png"
    assert report_path.is_file()
    assert markdown_path.is_file()
    assert contact_sheet.is_file() and contact_sheet.stat().st_size > 0

    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["measurements"]["duration_seconds"] == pytest.approx(4.0, abs=0.08)
    assert report["measurements"]["frame_rate"] == pytest.approx(25.0)
    assert report["measurements"]["frame_count"] == 100
    assert report["measurements"]["video"]["resolution"] == {"width": 320, "height": 180}
    assert report["measurements"]["video"]["codec"] == "h264"
    assert report["measurements"]["audio_codec"] == "aac"
    loudness = report["measurements"]["audio_loudness"]
    assert loudness["status"] == "measured"
    assert math.isfinite(loudness["integrated_lufs"])
    assert math.isfinite(loudness["true_peak_dbtp"])
    assert isinstance(report["measurements"]["black_frame_intervals"], list)
    assert isinstance(report["measurements"]["silence_intervals"], list)
    assert report["human_review"]["required"] is True
    assert report["human_review"]["visual_quality_assessed"] is False
    assert stdout["files"]["contact_sheet"] == str(contact_sheet)
    markdown = markdown_path.read_text(encoding="utf-8")
    assert "Human review required" in markdown
    assert "does not assess or certify visual quality" in markdown
    assert "Frame contact sheet" in markdown




def test_evidence_reports_measured_start_middle_and_trailing_silence(tmp_path):
    source = make_silence_fixture(tmp_path / "known-silence.mp4")
    report = create_evidence_report(source, output_dir=tmp_path / "known-silence-evidence")
    intervals = report["measurements"]["silence_intervals"]
    assert len(intervals) == 3, intervals
    expected = [(0.0, 1.0), (2.0, 3.0), (4.0, 6.0)]
    for measured, (start, end) in zip(intervals, expected):
        assert measured["start"] == pytest.approx(start, abs=0.1)
        assert measured["end"] == pytest.approx(end, abs=0.1)


def test_video_only_evidence_marks_audio_not_present_and_still_verifies(tmp_path):
    source = make_video_only(tmp_path / "video-only.mp4")
    report = create_evidence_report(source, output_dir=tmp_path / "video-only-evidence")
    assert report["verification"]["passed"] is True
    assert report["measurements"]["audio_codec"] is None
    assert report["measurements"]["audio_loudness"]["status"] == "not_present"
    assert report["measurements"]["silence_intervals"] == []
    assert Path(report["files"]["contact_sheet"]).is_file()


def test_evidence_rejects_missing_input_and_invalid_contact_sheet_options(tmp_path):
    with pytest.raises(Exception):
        create_evidence_report(tmp_path / "missing.mp4")
    source = make_video_only(tmp_path / "valid.mp4")
    with pytest.raises(ValueError, match="samples"):
        create_evidence_report(source, output_dir=tmp_path / "bad", samples=0)
