from __future__ import annotations
import json
import shutil
import subprocess
import sys
from pathlib import Path
import pytest
from jsonschema import validate as validate_schema
from media.adapters import audio_annotations, pacing_annotations, scene_timeline, skill_evidence
from media.audio import _tempo, analyze_audio
from media.errors import ProbeError
from media.probe import probe_media
from media.scenes import detect_scenes
from media.visual import analyze_visual
from media.motion import analyze_motion
from omniedit_common.models import Timeline
from omniedit_common.validation import validate_timeline

ROOT = Path(__file__).resolve().parents[2]
FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
pytestmark = pytest.mark.skipif(not FFMPEG or not FFPROBE, reason="FFmpeg/FFprobe not installed")

@pytest.fixture
def synthetic_av(tmp_path):
    output = tmp_path / "synthetic.mp4"
    command = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "color=c=black:s=160x90:r=10:d=2",
        "-f", "lavfi", "-i", "color=c=white:s=160x90:r=10:d=2",
        "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=8000:duration=4",
        "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
        "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest", str(output)]
    subprocess.run(command, check=True, capture_output=True)
    return output

def test_probe_returns_normalized_streams(synthetic_av):
    result = probe_media(synthetic_av)
    assert result["duration_seconds"] == pytest.approx(4, abs=0.2)
    assert result["video_streams"] and result["audio_streams"]
    assert result["video_streams"][0]["width"] == 160

def test_scene_detector_finds_synthetic_transition(synthetic_av):
    result = detect_scenes(synthetic_av, threshold=0.1)
    assert result["available"] is True
    assert result["cuts"]
    assert any(abs(row["time_seconds"] - 2.0) < 0.5 for row in result["cuts"])

def test_audio_metrics_detect_nonempty_tone(synthetic_av):
    result = analyze_audio(synthetic_av)
    assert result["duration_seconds"] == pytest.approx(4, abs=0.15)
    assert result["peak_dbfs"] < 0
    assert result["rms_dbfs"] < 0
    # AAC encoders may append a short priming/padding tail; no silence should occur within the tone body.
    assert all(row["start_seconds"] >= 3.8 for row in result["silence_regions"])

def test_silence_and_clipping_accounting(tmp_path):
    silent = tmp_path / "silence.wav"
    clipped = tmp_path / "clipped.wav"
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "anullsrc=r=8000:cl=mono", "-t", "2",
        "-c:a", "pcm_f32le", str(silent)], check=True, capture_output=True)
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "aevalsrc=1.5*sin(2*PI*440*t):s=8000:d=1",
        "-c:a", "pcm_f32le", str(clipped)], check=True, capture_output=True)
    silence_result = analyze_audio(silent, silence_threshold_db=-40)
    clipping_result = analyze_audio(clipped)
    assert silence_result["silence_regions"]
    assert clipping_result["clipped_samples"] > 0

def test_tempo_estimator_returns_none_for_flat_signal():
    assert _tempo([0.0] * 1000, 0.02) is None

def test_adapters_preserve_unknown_semantics():
    evidence = {
        "probe": {"duration_seconds": 4, "video_streams": [], "streams": []},
        "scene_analysis": {"cuts": [{"time_seconds": 2.0}]},
        "audio_analysis": {"tempo_estimate_bpm": None, "limitations": []}
    }
    timeline = scene_timeline(evidence)
    assert [(x["start"], x["end"]) for x in timeline["shots"]] == [(0, 2), (2, 4)]
    assert pacing_annotations(evidence)["mean_shot_duration_seconds"] == 2
    assert skill_evidence(evidence)["cutting-on-action"]["action_phase_inferred"] is False

def test_probe_rejects_missing_file(tmp_path):
    with pytest.raises(ProbeError):
        probe_media(tmp_path / "missing.mp4")

def test_invalid_scene_threshold_rejected(synthetic_av):
    with pytest.raises(ValueError):
        detect_scenes(synthetic_av, threshold=0)

def test_audio_annotations_keep_empty_values():
    result = audio_annotations({"audio_analysis": {"rms_dbfs": None, "silence_regions": []}})
    assert result["rms_dbfs"] is None
    assert result["silence_regions"] == []

def test_cli_writes_valid_evidence_pack(synthetic_av, tmp_path):
    output = tmp_path / "evidence.json"
    result = subprocess.run(
        [sys.executable, "-m", "media.annotate", str(synthetic_av),
         "--output", str(output), "--no-audio"],
        cwd=ROOT, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    evidence = json.loads(output.read_text(encoding="utf-8"))
    schema = json.loads((ROOT / "media" / "schemas" / "evidence.schema.json").read_text(encoding="utf-8"))
    validate_schema(evidence, schema)
    assert evidence["source"]["name"] == synthetic_av.name
    assert evidence["audio_analysis"] is None


def test_scene_adapter_satisfies_shared_timeline_contract():
    evidence = {
        "probe": {"duration_seconds": 3.0, "video_streams": [{"avg_frame_rate": "25/1"}]},
        "scene_analysis": {"cuts": [{"time_seconds": 1.0}, {"time_seconds": 2.0}]}
    }
    adapted = scene_timeline(evidence)
    timeline = validate_timeline(Timeline.from_dict(adapted))
    assert len(timeline.shots) == 3
    assert timeline.shots[0].start == 0.0
    assert timeline.shots[-1].end == 3.0


def test_cli_refuses_to_overwrite_source(synthetic_av):
    result = subprocess.run(
        [sys.executable, "-m", "media.annotate", str(synthetic_av),
         "--output", str(synthetic_av)],
        cwd=ROOT, capture_output=True, text=True, check=False)
    assert result.returncode == 2
    assert "must not overwrite the source" in result.stderr
    assert probe_media(synthetic_av)["video_streams"]


def test_optional_visual_sampling_and_motion_metrics(synthetic_av):
    visual = analyze_visual(synthetic_av, interval_seconds=1.0, max_frames=10)
    motion = analyze_motion(synthetic_av, interval_seconds=0.25, max_pairs=20)
    assert visual["available"] is True
    assert visual["sample_count"] >= 3
    assert len(visual["samples"][0]["hue_histogram_12"]) == 12
    assert motion["available"] is True
    assert motion["sample_count"] > 0
    assert motion["samples"][0]["mean_magnitude_px"] >= 0


def test_optional_analysis_rejects_non_finite_intervals():
    with pytest.raises(ValueError):
        analyze_visual("not-used.mp4", interval_seconds=float("nan"))
    with pytest.raises(ValueError):
        analyze_motion("not-used.mp4", interval_seconds=float("inf"))
