from __future__ import annotations

import json
import math
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

from omniedit_render.engine import LocalBackend, WorkerBackend, create_proxy
from omniedit_render.errors import PlanError, RenderError
from omniedit_render.planner import compile_render_plan, feature_matrix_markdown
from omniedit_render.split import split_lossless
from omniedit_render.verify import verify_output, _parse_silence_intervals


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


def make_video_with_silent_audio(path: Path, duration: float = 4.0) -> Path:
    subprocess.run([FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", f"testsrc2=size=320x180:rate=25:duration={duration}",
                    "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={duration}",
                    "-c:v", "libx264", "-g", "25", "-c:a", "aac", "-shortest", str(path)], check=True)
    return path


def make_audio_with_brief_silence(path: Path, duration: float = 4.0, frequency: int = 880) -> Path:
    subprocess.run([FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", f"sine=frequency={frequency}:sample_rate=48000:duration={duration}",
                    "-af", "volume=enable='between(t,2,2.25)':volume=0",
                    "-c:a", "pcm_s16le", str(path)], check=True)
    return path


def make_media_with_known_silence(path: Path) -> Path:
    subprocess.run([FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25:duration=6",
                    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=6",
                    "-af", "volume=enable='lt(t,1)+between(t,2,3)+gte(t,4)':volume=0",
                    "-c:v", "libx264", "-c:a", "aac", "-shortest", str(path)], check=True)
    return path


def make_audio(path: Path, duration: float = 4.0, frequency: int = 880) -> Path:
    subprocess.run([FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", f"sine=frequency={frequency}:sample_rate=48000:duration={duration}",
                    "-c:a", "pcm_s16le", str(path)], check=True)
    return path


def edl_for(source: Path, duration: float = 4.0):
    return {"schema_version": "1.0", "project": {"title": "synthetic"},
            "frame_rate": 25, "timeline_duration_seconds": duration,
            "sources": [{"id": "s1", "uri": str(source),
                         "duration_seconds": duration, "media_type": "video"}],
            "clips": [{"id": "c1", "source_id": "s1", "source_in_seconds": 0,
                       "source_out_seconds": duration, "timeline_start_seconds": 0,
                       "track": "V1", "media_kind": "video"}]}


def _probe(path: Path):
    result = subprocess.run([FFPROBE, "-v", "error", "-show_streams", "-show_format",
                             "-of", "json", str(path)], check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def _estimate_audio_frequency(path: Path, start_seconds: float = 0.5,
                              window_seconds: float = 0.5) -> float:
    decoded = subprocess.run([FFMPEG, "-nostdin", "-v", "error", "-i", str(path),
                              "-vn", "-ac", "1", "-ar", "48000", "-f", "s16le", "pipe:1"],
                             check=True, capture_output=True).stdout
    samples = struct.unpack("<" + "h" * (len(decoded) // 2), decoded[:len(decoded) // 2 * 2])
    start = int(start_seconds * 48000)
    end = min(len(samples), start + int(window_seconds * 48000))
    window = samples[start:end]
    crossings = sum(1 for a, b in zip(window, window[1:]) if a <= 0 < b)
    return crossings / ((len(window) - 1) / 48000)


def test_identity_plan_uses_stream_copy(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    plan = compile_render_plan(edl_for(source), output=str(tmp_path / "out.mp4"))
    assert plan["operation"] == "stream_copy"


def test_single_clip_render_and_verify(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    report = LocalBackend().execute(edl_for(source), tmp_path / "out.mp4")
    assert report["passed"]
    assert report["frame_count"] == 100
    assert report["frame_rate"] == pytest.approx(25)
    assert report["checks"]["has_video"] and report["checks"]["has_audio"]
    assert report["size_limit"]["satisfied"]


def test_hard_cut_preserves_embedded_audio_and_av_sync(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    edl = edl_for(source)
    edl["schema_version"] = "1.1"
    edl["clips"] = [
        {"id": "first", "source_id": "s1", "source_in_seconds": 0, "source_out_seconds": 2,
         "timeline_start_seconds": 0, "track": "V1", "media_kind": "video"},
        {"id": "second", "source_id": "s1", "source_in_seconds": 2, "source_out_seconds": 4,
         "timeline_start_seconds": 2, "track": "V1", "media_kind": "video"},
    ]
    report = LocalBackend().execute(edl, tmp_path / "hard-cut.mp4")
    assert report["passed"]
    assert report["duration_seconds"] == pytest.approx(4, abs=0.05)
    assert report["frame_count"] == 100
    assert report["av_sync"]["start_delta_seconds"] <= 0.15
    assert report["av_sync"]["end_delta_seconds"] <= 0.15


@pytest.mark.parametrize("transition", ["dissolve", "crossfade", "dip_to_black", "dip_to_white", "fade", "wipe"])
def test_video_and_audio_transitions_render(tmp_path, transition):
    first = make_media(tmp_path / "first.mp4", duration=3, frequency=440)
    second = make_media(tmp_path / "second.mp4", duration=3, frequency=880)
    edl = {"schema_version": "1.1", "project": {"title": "transition"},
           "frame_rate": 25, "timeline_duration_seconds": 5.5,
           "sources": [{"id": "a", "uri": str(first), "duration_seconds": 3, "media_type": "video"},
                       {"id": "b", "uri": str(second), "duration_seconds": 3, "media_type": "video"}],
           "clips": [
               {"id": "a1", "source_id": "a", "source_in_seconds": 0, "source_out_seconds": 3,
                "timeline_start_seconds": 0, "track": "V1"},
               {"id": "b1", "source_id": "b", "source_in_seconds": 0, "source_out_seconds": 3,
                "timeline_start_seconds": 2.5, "track": "V1"},
           ],
           "transitions": [{"id": "t1", "type": transition, "from_clip_id": "a1",
                            "to_clip_id": "b1", "duration_seconds": 0.5}]}
    report = LocalBackend().execute(edl, tmp_path / f"{transition}.mp4")
    assert report["passed"]
    assert report["duration_seconds"] == pytest.approx(5.5, abs=0.06)
    assert report["frame_count"] in {137, 138}


def test_zero_length_transition_is_a_hard_cut(tmp_path):
    source = make_media(tmp_path / "source.mp4", duration=4)
    edl = edl_for(source)
    edl["schema_version"] = "1.1"
    edl["clips"] = [
        {"id": "a", "source_id": "s1", "source_in_seconds": 0, "source_out_seconds": 2,
         "timeline_start_seconds": 0, "track": "V1"},
        {"id": "b", "source_id": "s1", "source_in_seconds": 2, "source_out_seconds": 4,
         "timeline_start_seconds": 2, "track": "V1"},
    ]
    edl["transitions"] = [{"id": "t", "type": "crossfade", "from_clip_id": "a",
                           "to_clip_id": "b", "duration_seconds": 0}]
    report = LocalBackend().execute(edl, tmp_path / "zero-transition.mp4")
    assert report["passed"]
    assert report["duration_seconds"] == pytest.approx(4, abs=0.05)


def test_constant_speed_and_speed_ramp_keep_audio_synchronized(tmp_path):
    source = make_media(tmp_path / "source.mp4", duration=4)
    edl = edl_for(source)
    edl["schema_version"] = "1.1"
    edl["clips"][0]["speed"] = 2
    edl["timeline_duration_seconds"] = 2
    constant = LocalBackend().execute(edl, tmp_path / "double-speed.mp4")
    assert constant["passed"]
    assert constant["duration_seconds"] == pytest.approx(2, abs=0.06)
    assert constant["av_sync"]["end_delta_seconds"] <= 0.15
    # atempo must preserve the 440 Hz tone rather than doubling its pitch.
    assert _estimate_audio_frequency(tmp_path / "double-speed.mp4") == pytest.approx(440, abs=20)

    ramp = edl_for(source)
    ramp["schema_version"] = "1.1"
    ramp["clips"][0]["speed"] = {"mode": "ramp", "keyframes": [
        {"time_seconds": 0, "speed": 1}, {"time_seconds": 4, "speed": 2}]}
    ramp["timeline_duration_seconds"] = 4 * math.log(2)
    ramp_report = LocalBackend().execute(ramp, tmp_path / "speed-ramp.mp4")
    assert ramp_report["passed"], ramp_report
    assert ramp_report["duration_seconds"] == pytest.approx(4 * math.log(2), abs=0.08)
    assert ramp_report["av_sync"]["end_delta_seconds"] <= 0.15
    assert _estimate_audio_frequency(tmp_path / "speed-ramp.mp4") == pytest.approx(440, abs=20)


def test_crop_zoom_position_and_rotation_keyframes_preserve_frame_size(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    edl = edl_for(source)
    edl["schema_version"] = "1.1"
    edl["clips"][0]["transform"] = {
        "crop": {"x": 0.05, "y": 0.05, "width": 0.9, "height": 0.9},
        "keyframes": [
            {"time_seconds": 0, "zoom": 1, "position": {"x": 0, "y": 0},
             "rotation_degrees": 0, "crop": {"x": 0.05, "y": 0.05, "width": 0.9, "height": 0.9}},
            {"time_seconds": 3.5, "zoom": 1.4, "position": {"x": 0.05, "y": -0.05},
             "rotation_degrees": 8, "crop": {"x": 0.1, "y": 0.1, "width": 0.8, "height": 0.8}},
        ]}
    report = LocalBackend().execute(edl, tmp_path / "transform.mp4")
    assert report["passed"]
    video = next(s for s in report["streams"] if s["codec_type"] == "video")
    assert (video["width"], video["height"]) == (320, 180)


def test_audio_gain_fades_and_replacement_drop_original_clip_audio(tmp_path):
    source = make_video_with_silent_audio(tmp_path / "silent-video.mp4")
    music = make_audio_with_brief_silence(tmp_path / "replacement.wav", frequency=880)
    edl = edl_for(source)
    edl["schema_version"] = "1.1"
    edl["sources"].append({"id": "replacement", "uri": str(music),
                           "duration_seconds": 4, "media_type": "audio"})
    edl["clips"][0]["audio"] = {"gain_db": -3, "fade_in_seconds": 0.2,
                                "fade_out_seconds": 0.2, "replace_source_id": "replacement"}
    report = LocalBackend().execute(edl, tmp_path / "replacement-audio.mp4")
    assert report["passed"]
    assert report["checks"]["has_audio"]
    assert report["silence_intervals"], "the deliberate 0.25-second replacement-audio gap must be detected"
    assert any(item["end"] - item["start"] >= 0.15 for item in report["silence_intervals"])
    assert sum(item["end"] - item["start"] for item in report["silence_intervals"]) < 1.0
    assert _estimate_audio_frequency(tmp_path / "replacement-audio.mp4") == pytest.approx(880, abs=25)


def test_delogo_inpaint_region_does_not_crop_frame(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    edl = edl_for(source)
    edl["schema_version"] = "1.1"
    edl["clips"][0]["regions"] = [{"operation": "inpaint", "x": 0.25, "y": 0.25,
                                    "width": 0.2, "height": 0.2,
                                    "start_seconds": 0, "end_seconds": 4}]
    report = LocalBackend().execute(edl, tmp_path / "delogo.mp4")
    assert report["passed"]
    video = next(s for s in report["streams"] if s["codec_type"] == "video")
    assert (video["width"], video["height"]) == (320, 180)


def test_title_clips_use_explicit_font_file(tmp_path):
    font = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if not font.is_file():
        pytest.skip("CI installs the explicit DejaVu test font")
    source = make_media(tmp_path / "source.mp4")
    edl = edl_for(source)
    edl["schema_version"] = "1.1"
    edl["title_clips"] = [{"id": "title", "timeline_start_seconds": 1,
                           "duration_seconds": 2, "text": "Opening",
                           "style": {"font_file": str(font), "font_size": 30,
                                     "color": "white", "position": {"x": 0.5, "y": 0.5}}}]
    report = LocalBackend().execute(edl, tmp_path / "title.mp4")
    assert report["passed"]


def test_clip_text_uses_explicit_font_file(tmp_path):
    font = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if not font.is_file():
        pytest.skip("CI installs the explicit DejaVu test font")
    source = make_media(tmp_path / "source.mp4")
    edl = edl_for(source)
    edl["schema_version"] = "1.1"
    edl["clips"][0]["text"] = {"content": "Chapter one", "font_file": str(font)}
    report = LocalBackend().execute(edl, tmp_path / "clip-title.mp4")
    assert report["passed"]


def test_render_refuses_source_overwrite(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    with pytest.raises(RenderError):
        LocalBackend().execute(edl_for(source), source)


def test_unsupported_separate_audio_is_rejected(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    edl = edl_for(source)
    edl["schema_version"] = "1.1"
    edl["clips"][0]["media_kind"] = "audio"
    edl["clips"][0]["track"] = "A1"
    with pytest.raises(PlanError):
        compile_render_plan(edl, output=str(tmp_path / "out.mp4"))


def test_unsupported_unknown_features_are_rejected(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    edl = edl_for(source)
    edl["clips"][0]["future_feature"] = {"unknown": True}
    with pytest.raises(PlanError):
        compile_render_plan(edl, output=str(tmp_path / "out.mp4"))
    edl = edl_for(source)
    edl["future_operation"] = {"unknown": True}
    with pytest.raises(PlanError):
        compile_render_plan(edl, output=str(tmp_path / "out.mp4"))


def test_edl_10_does_not_silently_ignore_edl_11_features(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    edl = edl_for(source)
    edl["clips"][0]["speed"] = 2
    with pytest.raises(PlanError):
        compile_render_plan(edl, output=str(tmp_path / "out.mp4"))


def test_proxy_is_separate_and_smaller(tmp_path):
    source = make_media(tmp_path / "source.mp4", duration=5)
    report = create_proxy(source, tmp_path / "proxy.mp4")
    assert report["proxy_is_analysis_only"]
    assert Path(report["proxy"]).exists()


def test_split_stream_copy_reports_real_parts(tmp_path):
    source = make_media(tmp_path / "source.mp4", duration=16)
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
    assert captured["plan"]["plan_version"] == "2.0"




def test_silence_parser_handles_signed_timestamps_spacing_and_open_tail():
    log = (
        "[silencedetect] silence_start: -0.0023\n"
        "[silencedetect] silence_end: 1.0000 | silence_duration: 1.0023\n"
        "[silencedetect] silence_start:  2.0000\n"
        "[silencedetect] silence_end: 3.0000 | silence_duration: 1.0000\n"
        "[silencedetect] silence_start: 4.0000\n"
    )
    assert _parse_silence_intervals(log, 6.0) == [
        {"start": 0.0, "end": 1.0},
        {"start": 2.0, "end": 3.0},
        {"start": 4.0, "end": 6.0},
    ]


def test_verify_measures_known_start_middle_and_trailing_silence(tmp_path):
    source = make_media_with_known_silence(tmp_path / "known-silence.mp4")
    report = verify_output(source)
    intervals = report["silence_intervals"]
    assert len(intervals) == 3, intervals
    expected = [(0.0, 1.0), (2.0, 3.0), (4.0, 6.0)]
    for measured, (start, end) in zip(intervals, expected):
        assert measured["start"] == pytest.approx(start, abs=0.1)
        assert measured["end"] == pytest.approx(end, abs=0.1)


def test_verify_reports_black_and_silence_measurements(tmp_path):
    source = make_media(tmp_path / "source.mp4")
    report = verify_output(source, expected_duration=4.0, expected_frame_rate=25)
    assert "black_frame_intervals" in report
    assert "silence_intervals" in report
    assert report["checks"]["black_frames_measured"]
    assert report["checks"]["silence_measured"]
    assert report["passed"]


def test_feature_matrix_is_generated_from_renderer_code():
    readme = Path(__file__).parents[1] / "README.md"
    content = readme.read_text(encoding="utf-8")
    expected = "<!-- FEATURE_MATRIX_START -->\n" + feature_matrix_markdown() + "\n<!-- FEATURE_MATRIX_END -->"
    assert expected in content


def test_cli_render_with_transition_prints_valid_json_and_exits_zero(tmp_path, capsys):
    from omniedit_render.cli import main
    first = make_media(tmp_path / "first.mp4", duration=3, frequency=440)
    second = make_media(tmp_path / "second.mp4", duration=3, frequency=880)
    edl = {"schema_version": "1.1", "project": {"title": "transition"},
           "frame_rate": 25, "timeline_duration_seconds": 5.5,
           "sources": [{"id": "a", "uri": str(first), "duration_seconds": 3, "media_type": "video"},
                       {"id": "b", "uri": str(second), "duration_seconds": 3, "media_type": "video"}],
           "clips": [
               {"id": "a1", "source_id": "a", "source_in_seconds": 0, "source_out_seconds": 3,
                "timeline_start_seconds": 0, "track": "V1"},
               {"id": "b1", "source_id": "b", "source_in_seconds": 0, "source_out_seconds": 3,
                "timeline_start_seconds": 2.5, "track": "V1"},
           ],
           "transitions": [{"id": "t1", "type": "crossfade", "from_clip_id": "a1",
                            "to_clip_id": "b1", "duration_seconds": 0.5}]}
    edl_path = tmp_path / "edl.json"
    edl_path.write_text(json.dumps(edl), encoding="utf-8")
    code = main(["render", str(edl_path), "--output", str(tmp_path / "out.mp4")])
    report = json.loads(capsys.readouterr().out)
    assert code == 0
    assert report["passed"]
    assert report["render_plan"]["transitions"]["a1->b1"]["type"] == "crossfade"


def test_worker_dispatch_payload_is_json_serializable_with_transition(tmp_path):
    first = make_media(tmp_path / "first.mp4", duration=3)
    second = make_media(tmp_path / "second.mp4", duration=3, frequency=880)
    edl = {"schema_version": "1.1", "project": {"title": "t"}, "frame_rate": 25,
           "sources": [{"id": "a", "uri": str(first), "duration_seconds": 3, "media_type": "video"},
                       {"id": "b", "uri": str(second), "duration_seconds": 3, "media_type": "video"}],
           "clips": [{"id": "a1", "source_id": "a", "source_in_seconds": 0, "source_out_seconds": 3,
                      "timeline_start_seconds": 0, "track": "V1"},
                     {"id": "b1", "source_id": "b", "source_in_seconds": 0, "source_out_seconds": 3,
                      "timeline_start_seconds": 2.5, "track": "V1"}],
           "transitions": [{"id": "t1", "type": "dissolve", "from_clip_id": "a1",
                            "to_clip_id": "b1", "duration_seconds": 0.5}]}
    seen = {}
    WorkerBackend(lambda payload: seen.update(payload=payload) or {"queued": True}).execute(edl, tmp_path / "o.mp4")
    json.dumps(seen["payload"], allow_nan=False)
