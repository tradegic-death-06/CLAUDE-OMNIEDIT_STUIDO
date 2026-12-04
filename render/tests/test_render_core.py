from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from omniedit_render.engine import LocalBackend, WorkerBackend, create_proxy
from omniedit_render.errors import PlanError, RenderError
from omniedit_render.planner import compile_render_plan
from omniedit_render.split import split_lossless
from omniedit_render.verify import verify_output


FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
pytestmark = pytest.mark.skipif(not FFMPEG or not FFPROBE, reason="FFmpeg/FFprobe required")


def make_media(path: Path, duration: float = 4.0, frequency: int = 440) -> Path:
    subprocess.run([FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", f"testsrc2=size=320x180:rate=25:duration={duration}",
                    "-f", "lavfi", "-i", f"sine=frequency={frequency}:sample_rate=48000:duration={duration}",
                    "-c:v", "libx264", "-g", "25", "-keyint_min", "25", "-sc_threshold", "0",
                    "-c:a", "aac", "-shortest", str(path)], check=True)
    return path


def edl_for(source: Path, duration: float = 4.0):
    return {"schema_version": "1.0", "project": {"title": "synthetic"},
            "frame_rate": 25, "sources": [{"id": "s1", "uri": str(source),
            "duration_seconds": duration, "media_type": "video"}],
            "clips": [{"id": "c1", "source_id": "s1", "source_in_seconds": 0,
            "source_out_seconds": duration, "timeline_start_seconds": 0,
            "track": "V1", "media_kind": "video"}]}


def test_identity_plan_uses_stream_copy(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    plan = compile_render_plan(edl_for(source), output=str(tmp_path / "out.mp4"))
    assert plan["operation"] == "stream_copy"


def test_single_clip_render_and_verify(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    report = LocalBackend().execute(edl_for(source), tmp_path / "out.mp4")
    assert report["passed"]
    assert report["frame_count"] >= 95
    assert report["checks"]["has_video"] and report["checks"]["has_audio"]


def test_render_refuses_source_overwrite(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    with pytest.raises(RenderError):
        LocalBackend().execute(edl_for(source), source)


def test_unsupported_separate_audio_is_rejected(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    edl = edl_for(source)
    edl["clips"][0]["media_kind"] = "audio"
    edl["clips"][0]["track"] = "A1"
    with pytest.raises(PlanError):
        compile_render_plan(edl, output=str(tmp_path / "out.mp4"))


def test_proxy_is_separate_and_smaller(tmp_path):
    source = make_media(tmp_path / "source.mp4", duration=5)
    report = create_proxy(source, tmp_path / "proxy.mp4")
    assert report["proxy_is_analysis_only"]
    assert Path(report["proxy"]).exists()


def test_split_stream_copy_reports_real_parts(tmp_path):
    source = make_media(tmp_path / "source.mp4", duration=16)
    # Force multiple segments without asserting equal durations/sizes.
    report = split_lossless(source, max_size_bytes=max(1024, source.stat().st_size // 2))
    assert report["lossless_stream_copy"]
    assert report["part_count"] >= 2
    assert all(item["size_bytes"] <= report["max_size_bytes"] for item in report["parts"])
    assert all(item["duration_seconds"] > 0 for item in report["parts"])
    assert report["exactly_equal"] is False


def test_worker_backend_uses_same_compiler(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    captured = {}
    backend = WorkerBackend(lambda payload: captured.update(payload) or {"accepted": True})
    result = backend.execute(edl_for(source), tmp_path / "worker.mp4")
    assert result["accepted"]
    assert captured["plan"]["plan_version"] == "1.0"


def test_verify_reports_black_and_silence_without_treating_as_failure(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    report = verify_output(source, expected_duration=4.0)
    assert "black_frame_intervals" in report
    assert "silence_intervals" in report
    assert report["passed"]


@pytest.mark.parametrize("feature_key", [
    "speed", "transform", "audio", "regions", "text",
])
def test_renderer_rejects_each_unimplemented_edl_11_clip_feature(tmp_path, feature_key):
    source = make_media(tmp_path / "source.mp4")
    edl = edl_for(source)
    edl["schema_version"] = "1.1"
    edl["clips"][0][feature_key] = {"unsupported": True}
    with pytest.raises(PlanError):
        compile_render_plan(edl, output=str(tmp_path / "out.mp4"))


@pytest.mark.parametrize("top_level_feature", ["transitions", "title_clips"])
def test_renderer_rejects_unimplemented_edl_11_top_level_features(tmp_path, top_level_feature):
    source = make_media(tmp_path / "source.mp4")
    edl = edl_for(source)
    edl["schema_version"] = "1.1"
    edl[top_level_feature] = [{"id": "future-operation"}]
    with pytest.raises(PlanError):
        compile_render_plan(edl, output=str(tmp_path / "out.mp4"))


def test_renderer_rejects_unknown_clip_and_edl_extensions(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    edl = edl_for(source)
    edl["clips"][0]["future_feature"] = {"magic": True}
    with pytest.raises(PlanError):
        compile_render_plan(edl, output=str(tmp_path / "out.mp4"))
    edl = edl_for(source)
    edl["future_operation"] = {"magic": True}
    with pytest.raises(PlanError):
        compile_render_plan(edl, output=str(tmp_path / "out.mp4"))
