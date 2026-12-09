"""FFmpeg execution for the supported EDL 1.1 operation set."""
from __future__ import annotations

import json
import math
import re
import tempfile
from pathlib import Path
from typing import Any, Protocol

from .errors import PlanError, RenderError
from .ffmpeg import binary, ensure_new_output, run
from .planner import compile_render_plan
from .split import split_lossless
from .verify import verify_output


class RenderBackend(Protocol):
    def execute(self, edl: dict[str, Any], output: str | Path) -> dict[str, Any]: ...


def _probe(path: str) -> dict[str, Any]:
    result = run([binary("ffprobe"), "-v", "error", "-show_streams", "-show_format",
                  "-of", "json", path])
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RenderError(f"FFprobe returned invalid metadata for {path}") from exc


def _atempo(speed: float) -> str:
    if not math.isfinite(speed) or speed <= 0:
        raise PlanError("Audio tempo must be positive and finite")
    factors = []
    remaining = speed
    while remaining > 2.0 + 1e-9:
        factors.append(2.0)
        remaining /= 2.0
    while remaining < 0.5 - 1e-9:
        factors.append(0.5)
        remaining /= 0.5
    factors.append(remaining)
    return ",".join(f"atempo={value:.10g}" for value in factors)


def _ff_expr(value: float) -> str:
    return f"{value:.10g}"


def _interpolated_expression(frames: list[dict[str, Any]], field: str,
                             default: float, component: str | None = None) -> str:
    points = []
    for frame in frames:
        value = frame.get(field, default)
        if component is not None:
            value = value.get(component, default) if isinstance(value, dict) else default
        points.append((float(frame["time_seconds"]), float(value)))
    if not points:
        return _ff_expr(default)
    expr = _ff_expr(points[-1][1])
    for (ta, va), (tb, vb) in reversed(list(zip(points, points[1:]))):
        delta = tb - ta
        segment = f"({_ff_expr(va)}+({_ff_expr(vb-va)})*(t-{_ff_expr(ta)})/{_ff_expr(delta)})"
        expr = f"if(lt(t,{_ff_expr(tb)}),{segment},{expr})"
    return f"if(lt(t,{_ff_expr(points[0][0])}),{_ff_expr(points[0][1])},{expr})"


def _escape_filter_path(value: str) -> str:
    return value.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def _safe_color(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9#@.,]+", value):
        raise PlanError("Text color must be a simple FFmpeg color token")
    return value


def _drawtext(spec: dict[str, Any], *, width: int, height: int, start: float,
              end: float, text_path: Path) -> str:
    font = _escape_filter_path(spec["font_file"])
    text_file = _escape_filter_path(str(text_path))
    pos = spec["position"]
    x = _ff_expr(width * pos["x"]) + "-text_w/2"
    y = _ff_expr(height * pos["y"]) + "-text_h/2"
    color = _safe_color(spec["color"])
    parts = [f"fontfile='{font}'", f"textfile='{text_file}'",
             f"fontsize={_ff_expr(spec['font_size'])}", f"fontcolor={color}",
             f"x='{x}'", f"y='{y}'",
             f"enable='between(t,{_ff_expr(start)},{_ff_expr(end)})'"]
    if spec.get("background"):
        parts += ["box=1", f"boxcolor={_safe_color(spec['background'])}", "boxborderw=12"]
    return "drawtext=" + ":".join(parts)


def _transform_filters(transform: dict[str, Any] | None, *, width: int, height: int) -> list[str]:
    if not transform:
        return []
    frames = transform.get("keyframes", [])
    zoom = _interpolated_expression(frames, "zoom", transform.get("zoom", 1.0))
    px = _interpolated_expression(frames, "position", transform.get("position", {}).get("x", 0.0), "x")
    py = _interpolated_expression(frames, "position", transform.get("position", {}).get("y", 0.0), "y")
    crop = transform.get("crop", {"x": 0.0, "y": 0.0, "width": 1.0, "height": 1.0})
    cx = _interpolated_expression(frames, "crop", crop["x"], "x")
    cy = _interpolated_expression(frames, "crop", crop["y"], "y")
    cw = _interpolated_expression(frames, "crop", crop["width"], "width")
    ch = _interpolated_expression(frames, "crop", crop["height"], "height")
    scaled_w = f"max(2,trunc({_ff_expr(width)}*({zoom})/({cw})/2)*2)"
    scaled_h = f"max(2,trunc({_ff_expr(height)}*({zoom})/({ch})/2)*2)"
    x_expr = f"max(0,min(iw-ow,{_ff_expr(width)}*(({cx})+({cw})/2)*({zoom})/({cw})-{_ff_expr(width/2)}+({px})*{_ff_expr(width)}))"
    y_expr = f"max(0,min(ih-oh,{_ff_expr(height)}*(({cy})+({ch})/2)*({zoom})/({ch})-{_ff_expr(height/2)}+({py})*{_ff_expr(height)}))"
    filters = [f"scale=w='{scaled_w}':h='{scaled_h}':eval=frame:flags=lanczos",
               f"crop=w={width}:h={height}:x='{x_expr}':y='{y_expr}'"]
    rotation = _interpolated_expression(frames, "rotation_degrees",
                                         transform.get("rotation_degrees", 0.0))
    if frames or transform.get("rotation_degrees", 0):
        filters.append(f"rotate=angle='({rotation})*PI/180':ow={width}:oh={height}:c=black@0")
    return filters


def _region_filters(regions: list[dict[str, Any]], *, width: int, height: int) -> list[str]:
    filters = []
    for region in regions:
        x = max(0, round(width * region["x"]))
        y = max(0, round(height * region["y"]))
        w = max(2, round(width * region["width"]))
        h = max(2, round(height * region["height"]))
        # FFmpeg delogo performs local interpolation/inpainting without cropping
        # or changing the frame dimensions.
        enable = f"between(t,{_ff_expr(region['start_seconds'])},{_ff_expr(region['end_seconds'])})"
        filters.append(f"delogo=x={x}:y={y}:w={w}:h={h}:show=0:enable='{enable}'")
    return filters


def _clip_filters(plan: dict[str, Any], clip: dict[str, Any], index: int,
                  input_index: dict[str, int], probe_data: dict[str, dict[str, Any]],
                  width: int, height: int, temp: Path, graph: list[str]) -> tuple[str, str]:
    source = clip["source"]
    source_idx = input_index[source]
    streams = probe_data[source].get("streams", [])
    has_audio = any(item.get("codec_type") == "audio" for item in streams)
    replacement = clip.get("replacement_audio")
    audio_path = replacement or source
    audio_idx = input_index[audio_path]
    audio_streams = probe_data[audio_path].get("streams", [])
    if replacement and not any(item.get("codec_type") == "audio" for item in audio_streams):
        raise PlanError(f"Replacement audio source has no audio stream: {audio_path}")
    has_audio = bool(replacement) or has_audio
    video_labels, audio_labels = [], []
    for segment_index, segment in enumerate(clip["speed_segments"]):
        vlabel = f"v{index}s{segment_index}"
        alabel = f"a{index}s{segment_index}"
        vfilters = [
            f"trim=start={_ff_expr(segment['source_start'])}:end={_ff_expr(segment['source_end'])}",
            f"setpts=(PTS-STARTPTS)/{_ff_expr(segment['speed'])}",
            f"scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos",
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
            "setsar=1",
        ]
        graph.append(f"[{source_idx}:v:0]" + ",".join(vfilters) + f"[{vlabel}]")
        if has_audio:
            audio_start = segment["source_start"]
            audio_end = segment["source_end"]
            if replacement:
                audio_start = clip["audio"].get("replace_source_in_seconds", 0) + (
                    segment["source_start"] - clip["source_in_seconds"])
                audio_end = audio_start + (segment["source_end"] - segment["source_start"])
            afilters = [f"atrim=start={_ff_expr(audio_start)}:end={_ff_expr(audio_end)}",
                        "asetpts=PTS-STARTPTS", _atempo(segment["speed"]),
                        "apad", f"atrim=duration={_ff_expr(segment['duration_seconds'])}"]
            graph.append(f"[{audio_idx}:a:0]" + ",".join(afilters) + f"[{alabel}]")
        else:
            graph.append(f"anullsrc=r=48000:cl=stereo:d={_ff_expr(segment['duration_seconds'])}[{alabel}]")
        video_labels.append(f"[{vlabel}]")
        audio_labels.append(f"[{alabel}]")
    if len(video_labels) == 1:
        vout, aout = f"vclip{index}", f"aclip{index}"
        graph.append(f"{video_labels[0]}null[{vout}]")
        graph.append(f"{audio_labels[0]}anull[{aout}]")
    else:
        vout, aout = f"vclip{index}", f"aclip{index}"
        graph.append("".join(v + a for v, a in zip(video_labels, audio_labels))
                     + f"concat=n={len(video_labels)}:v=1:a=1[{vout}][{aout}]")
    fps_label = f"vclipfps{index}"
    graph.append(f"[{vout}]fps={_ff_expr(plan['frame_rate'])}[{fps_label}]")
    vout = fps_label
    vfilters = _transform_filters(clip.get("transform"), width=width, height=height)
    vfilters += _region_filters(clip.get("regions", []), width=width, height=height)
    text_spec = clip.get("text")
    if text_spec:
        text_path = temp / f"clip_{index}.txt"
        text_path.write_text(text_spec["content"], encoding="utf-8")
        vfilters.append(_drawtext(text_spec, width=width, height=height,
                                  start=0, end=clip["duration_seconds"], text_path=text_path))
    if vfilters:
        graph.append(f"[{vout}]" + ",".join(vfilters) + f"[vclipfx{index}]")
        vout = f"vclipfx{index}"
    audio = clip.get("audio", {})
    afilters = []
    gain = float(audio.get("gain_db", 0))
    if gain:
        afilters.append(f"volume={_ff_expr(gain)}dB")
    fade_in = float(audio.get("fade_in_seconds", 0))
    fade_out = float(audio.get("fade_out_seconds", 0))
    if fade_in > 0:
        afilters.append(f"afade=t=in:st=0:d={_ff_expr(fade_in)}")
    if fade_out > 0:
        afilters.append(f"afade=t=out:st={_ff_expr(clip['duration_seconds']-fade_out)}:d={_ff_expr(fade_out)}")
    if afilters:
        graph.append(f"[{aout}]" + ",".join(afilters) + f"[aclipfx{index}]")
        aout = f"aclipfx{index}"
    return vout, aout



def _json_safe(value: Any) -> Any:
    """Return a copy that JSON can encode; tuple dict keys become "a->b" strings."""
    if isinstance(value, dict):
        return {("->".join(str(part) for part in key) if isinstance(key, tuple) else key): _json_safe(item)
                for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


class LocalBackend:
    """Render locally with FFmpeg and verify the produced artifact."""

    def __init__(self, *, max_output_size_bytes: int | None = None):
        self.max_output_size_bytes = max_output_size_bytes

    def execute(self, edl: dict[str, Any], output: str | Path) -> dict[str, Any]:
        plan = compile_render_plan(edl, output=str(output))
        target = ensure_new_output(output, plan["source_paths"])
        if plan["operation"] == "stream_copy":
            clip = plan["clips"][0]
            metadata = _probe(clip["source"])
            video_stream = next((item for item in metadata.get("streams", []) if item.get("codec_type") == "video"), {})
            rate_text = video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate") or "0/0"
            try:
                from fractions import Fraction
                source_rate = float(Fraction(rate_text))
            except (ValueError, ZeroDivisionError, OverflowError):
                source_rate = 0.0
            if source_rate <= 0 or abs(source_rate - plan["frame_rate"]) > 0.01:
                plan["operation"] = "transcode"
        if plan["operation"] == "stream_copy":
            clip = plan["clips"][0]
            run([binary("ffmpeg"), "-nostdin", "-hide_banner", "-y", "-ss",
                 str(clip["source_in_seconds"]), "-i", clip["source"], "-t",
                 str(clip["duration_seconds"]), "-map", "0", "-c", "copy",
                 "-avoid_negative_ts", "make_zero", str(target)])
        else:
            source_paths = plan["source_paths"]
            probe_data = {path: _probe(path) for path in source_paths}
            first_stream = next((s for s in probe_data[plan["clips"][0]["source"]]["streams"]
                                 if s.get("codec_type") == "video"), None)
            if first_stream is None:
                raise PlanError("Every picture clip source must contain a video stream")
            width = int(first_stream.get("width") or 0)
            height = int(first_stream.get("height") or 0)
            width -= width % 2
            height -= height % 2
            if width < 2 or height < 2:
                raise PlanError("Source video dimensions are invalid")
            args = [binary("ffmpeg"), "-nostdin", "-hide_banner", "-y"]
            input_index = {}
            for path in source_paths:
                input_index[path] = len(input_index)
                args += ["-i", path]
            graph: list[str] = []
            with tempfile.TemporaryDirectory(prefix="omniedit-render-") as directory:
                temp = Path(directory)
                clip_labels = []
                for index, clip in enumerate(plan["clips"]):
                    clip_labels.append(_clip_filters(plan, clip, index, input_index,
                                                     probe_data, width, height, temp, graph))
                vcurrent, acurrent = clip_labels[0]
                current_duration = plan["clips"][0]["duration_seconds"]
                for index in range(1, len(clip_labels)):
                    previous, current = plan["clips"][index - 1], plan["clips"][index]
                    transition = plan["transitions"].get((previous["clip_id"], current["clip_id"]))
                    duration = transition["duration_seconds"] if transition else 0.0
                    vnext, anext = clip_labels[index]
                    vout, aout = f"vjoin{index}", f"ajoin{index}"
                    if duration <= 0:
                        graph.append(f"[{vcurrent}][{acurrent}][{vnext}][{anext}]concat=n=2:v=1:a=1[{vout}][{aout}]")
                        current_duration += current["duration_seconds"]
                    else:
                        if transition["filter"] is None:
                            raise PlanError("match_cut is a hard cut; its duration must be zero")
                        offset = current_duration - duration
                        graph.append(f"[{vcurrent}][{vnext}]xfade=transition={transition['filter']}:duration={_ff_expr(duration)}:offset={_ff_expr(offset)}[{vout}]")
                        graph.append(f"[{acurrent}][{anext}]acrossfade=d={_ff_expr(duration)}:c1=tri:c2=tri[{aout}]")
                        if transition["type"] in {"dip_to_black", "dip_to_white"}:
                            midpoint_envelope = (
                                f"if(between(t,{_ff_expr(offset)},{_ff_expr(offset+duration)}),"
                                f"abs(2*(t-{_ff_expr(offset)})/{_ff_expr(duration)}-1),1)"
                            )
                            graph.append(f"[{aout}]volume='{midpoint_envelope}':eval=frame[adip{index}]")
                            aout = f"adip{index}"
                        current_duration += current["duration_seconds"] - duration
                    vcurrent, acurrent = vout, aout
                for index, title in enumerate(plan["title_clips"]):
                    text_path = temp / f"title_{index}.txt"
                    text_path.write_text(title["content"], encoding="utf-8")
                    out_label = f"vtitle{index}"
                    graph.append(f"[{vcurrent}]" + _drawtext(
                        title, width=width, height=height, start=title["start_seconds"],
                        end=title["start_seconds"] + title["duration_seconds"],
                        text_path=text_path) + f"[{out_label}]")
                    vcurrent = out_label
                graph.append(f"[{vcurrent}]trim=duration={_ff_expr(plan['duration_seconds'])},setpts=PTS-STARTPTS[vfinal]")
                graph.append(f"[{acurrent}]atrim=duration={_ff_expr(plan['duration_seconds'])},asetpts=PTS-STARTPTS[afinal]")
                args += ["-filter_complex", ";".join(graph), "-map", "[vfinal]",
                         "-map", "[afinal]", "-c:v", "libx264", "-preset",
                         str(plan["video_preset"]), "-crf", str(plan["video_crf"]),
                         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a",
                         str(plan["audio_bitrate"]), "-movflags", "+faststart", str(target)]
                run(args)
        report = verify_output(target, expected_duration=plan["duration_seconds"],
                               expected_frame_rate=plan["frame_rate"])
        max_size = self.max_output_size_bytes or plan["max_output_size_bytes"]
        if report["size_bytes"] <= max_size:
            report["size_limit"] = {"max_size_bytes": max_size, "satisfied": True, "split": None}
            report["checks"]["size_within_limit_or_split"] = True
            report["passed"] = all(report["checks"].values())
        else:
            split_report = split_lossless(target, max_size_bytes=max_size)
            satisfied = all(part["size_bytes"] <= max_size for part in split_report.get("parts", []))
            report["size_limit"] = {"max_size_bytes": max_size, "satisfied": satisfied,
                                    "split": split_report}
            report["checks"]["size_within_limit_or_split"] = satisfied
            report["passed"] = all(report["checks"].values())
        report["render_plan"] = _json_safe(plan)
        return report


class WorkerBackend:
    """Adapter for a separately configured CI worker dispatcher."""
    def __init__(self, dispatch):
        if not callable(dispatch):
            raise TypeError("dispatch must be a callable worker dispatcher")
        self._dispatch = dispatch

    def execute(self, edl: dict[str, Any], output: str | Path) -> dict[str, Any]:
        plan = compile_render_plan(edl, output=str(output))
        return self._dispatch({"plan": _json_safe(plan), "output": str(output)})


def create_proxy(source: str | Path, output: str | Path, *, width: int = 960,
                 crf: int = 28) -> dict[str, Any]:
    source_path = Path(source).expanduser().resolve()
    if not source_path.is_file():
        raise PlanError(f"Source media does not exist: {source_path}")
    if width < 160 or width > 1920 or width % 2:
        raise ValueError("width must be an even integer between 160 and 1920")
    if crf < 18 or crf > 40:
        raise ValueError("crf must be between 18 and 40")
    target = ensure_new_output(output, [source_path])
    run([binary("ffmpeg"), "-nostdin", "-hide_banner", "-y", "-i", str(source_path),
         "-map", "0:v:0", "-map", "0:a?", "-vf", f"scale={width}:-2",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
         "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(target)])
    return {"source": str(source_path), "proxy": str(target),
            "source_size_bytes": source_path.stat().st_size,
            "proxy_size_bytes": target.stat().st_size,
            "proxy_is_analysis_only": True}
