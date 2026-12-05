"""Render execution and proxy generation."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol

from .errors import PlanError
from .ffmpeg import binary, ensure_new_output, run
from .planner import compile_render_plan
from .verify import verify_output


class RenderBackend(Protocol):
    def execute(self, edl: dict[str, Any], output: str | Path) -> dict[str, Any]: ...


class LocalBackend:
    """Execute supported EDL plans on the current machine."""

    def execute(self, edl: dict[str, Any], output: str | Path) -> dict[str, Any]:
        plan = compile_render_plan(edl, output=str(output))
        inputs = [clip["source"] for clip in plan["clips"]]
        target = ensure_new_output(output, inputs)
        if plan["operation"] == "stream_copy":
            clip = plan["clips"][0]
            run([binary("ffmpeg"), "-nostdin", "-hide_banner", "-y", "-ss",
                 str(clip["source_in_seconds"]), "-i", clip["source"], "-t",
                 str(clip["duration_seconds"]), "-map", "0", "-c", "copy",
                 "-avoid_negative_ts", "make_zero", str(target)])
        else:
            args = [binary("ffmpeg"), "-nostdin", "-hide_banner", "-y"]
            for clip in plan["clips"]:
                args += ["-i", clip["source"]]
            filters = []
            labels = []
            for i, clip in enumerate(plan["clips"]):
                start, end = clip["source_in_seconds"], clip["source_out_seconds"]
                filters.append(f"[{i}:v:0]trim=start={start}:end={end},setpts=PTS-STARTPTS[v{i}]")
                filters.append(f"[{i}:a:0]atrim=start={start}:end={end},asetpts=PTS-STARTPTS[a{i}]")
                labels.append(f"[v{i}][a{i}]")
            filters.append("".join(labels) + f"concat=n={len(labels)}:v=1:a=1[vout][aout]")
            args += ["-filter_complex", ";".join(filters), "-map", "[vout]", "-map", "[aout]",
                     "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                     "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(target)]
            run(args)
        report = verify_output(target, expected_duration=plan["duration_seconds"])
        report["render_plan"] = plan
        return report


class WorkerBackend:
    """Adapter for a separately configured CI worker dispatcher.

    Package A defines the common execution interface. Package B supplies the actual
    GitHub Actions workflow and dispatch implementation.
    """
    def __init__(self, dispatch):
        if not callable(dispatch):
            raise TypeError("dispatch must be a callable worker dispatcher")
        self._dispatch = dispatch

    def execute(self, edl: dict[str, Any], output: str | Path) -> dict[str, Any]:
        plan = compile_render_plan(edl, output=str(output))
        return self._dispatch({"plan": plan, "output": str(output)})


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
