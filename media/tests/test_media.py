from __future__ import annotations
import json
import math
import shutil
import subprocess
from pathlib import Path
import pytest
from media.adapters import audio_annotations, pacing_annotations, scene_timeline, skill_evidence
from media.audio import _estimate_tempo, analyze_audio
from media.errors import AnalysisError, DependencyError, ProbeError
from media.probe import probe_media
from media.scenes import detect_scenes

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
pytestmark = pytest.mark.skipif(not FFMPEG or not FFPROBE, reason="FFmpeg/FFprobe not installed")

@pytest.fixture
def synthetic_av(tmp_path):
    output = tmp_path / "synthetic.mp4"
    # Two constant-colour segments create a deterministic hard visual transition;
    # a low-amplitude tone ensures the audio stream is non-empty.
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
    assert result["silence_regions"] == []

def test_silence_and_clipping_accounting_with_wav(tmp_path):
    wav = tmp_path / "tone.wav"
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "aevalsrc=if(lt(t,1),0,if(lt(t,2),1,0)):s=8000:d=3",
        "-c:a", "pcm_f32le", str(wav)], check=True, capture_output=True)
    result = analyze_audio(wav, silence_threshold_db=-40)
    assert result["silence_regions"]
    assert result["clipped_samples"] > 0

def test_tempo_estimator_returns_none_for_flat_signal():
    assert _estimate_tempo([0.0] * 1000, 0.02) is None

def test_adapters_preserve_unknown_semantics():
    evidence = {
        "probe": {"duration_seconds": 4, "video_streams": [], "streams": []},
        "scene_analysis": {"cuts": [{"time_seconds": 2.0}]},
        "audio_analysis": {"tempo_estimate_bpm": None, "limitations": []}
    }
    timeline = scene_timeline(evidence)
    assert [(x["start"], x["end"]) for x in timeline["shots"]] == [(0, 2), (2, 4)]
    pacing = pacing_annotations(evidence)
    assert pacing["mean_shot_duration_seconds"] == 2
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
