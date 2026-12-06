"""Generate a render evidence pack: JSON, Markdown, loudness and contact sheet."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from .errors import RenderError
from .ffmpeg import binary, run
from .verify import verify_output


def _finite_metric(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _measure_loudness(source: Path, audio_present: bool) -> dict[str, Any]:
    if not audio_present:
        return {"status": "not_present", "reason": "No audio stream exists in the rendered file."}
    try:
        result = run([
            binary("ffmpeg"), "-nostdin", "-hide_banner", "-nostats", "-i", str(source),
            "-map", "0:a:0",
            "-af", "loudnorm=I=-24:TP=-2:LRA=7:print_format=json",
            "-f", "null", "-",
        ])
    except RenderError as exc:
        return {"status": "measurement_failed", "reason": str(exc)}
    match = re.search(r'\{\s*"input_i"\s*:.*?\}', result.stderr, re.DOTALL)
    if not match:
        return {"status": "measurement_unavailable",
                "reason": "FFmpeg did not return the loudnorm measurement block."}
    try:
        raw = json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        return {"status": "measurement_unavailable",
                "reason": f"Could not parse FFmpeg loudness output: {exc}"}
    return {
        "status": "measured",
        "integrated_lufs": _finite_metric(raw.get("input_i")),
        "true_peak_dbtp": _finite_metric(raw.get("input_tp")),
        "loudness_range_lu": _finite_metric(raw.get("input_lra")),
        "threshold_lufs": _finite_metric(raw.get("input_thresh")),
        "raw_measurements": raw,
        "method": "FFmpeg loudnorm analysis pass; no audio is written or normalized.",
    }


def _create_contact_sheet(source: Path, destination: Path, *,
                          samples: int, columns: int, width: int,
                          duration_seconds: float) -> None:
    if samples < 1 or samples > 64:
        raise ValueError("samples must be between 1 and 64")
    if columns < 1 or columns > samples:
        raise ValueError("columns must be between 1 and samples")
    if width < 64 or width > 1920:
        raise ValueError("contact-sheet width must be between 64 and 1920 pixels")
    if not math.isfinite(duration_seconds) or duration_seconds <= 0:
        raise RenderError("Cannot create a contact sheet without a valid video duration")
    rows = math.ceil(samples / columns)
    sample_rate = samples / duration_seconds
    filter_graph = (
        f"fps={sample_rate:.12f},"
        f"scale={width}:-1,"
        f"tile=layout={columns}x{rows}:nb_frames={samples}:padding=4:margin=4"
    )
    run([
        binary("ffmpeg"), "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(source), "-an", "-vf", filter_graph, "-frames:v", "1",
        str(destination),
    ])
    if not destination.is_file() or destination.stat().st_size == 0:
        raise RenderError("FFmpeg did not create the requested frame contact sheet")


def _interval_lines(intervals: list[dict[str, float]]) -> list[str]:
    if not intervals:
        return ["- None detected by the configured detector."]
    return [
        f"- {item['start']:.3f}s to {item['end']:.3f}s "
        f"({max(0.0, item['end'] - item['start']):.3f}s)"
        for item in intervals
    ]


def _markdown(report: dict[str, Any]) -> str:
    measured = report["measurements"]
    video = measured["video"]
    audio = measured["audio_loudness"]
    resolution = video["resolution"]
    lines = [
        "# Render Verification Evidence",
        "",
        f"- Source: {report['source']['path']}",
        f"- File size: {report['source']['size_bytes']:,} bytes",
        f"- Measured duration: {measured['duration_seconds']:.3f} seconds",
        f"- Frame rate: {measured['frame_rate'] if measured['frame_rate'] is not None else 'unavailable'} fps",
        f"- Frame count: {measured['frame_count']}",
        f"- Resolution: {resolution['width']} × {resolution['height']}",
        f"- Video codec: {video['codec'] or 'unavailable'}",
        f"- Audio codec: {measured['audio_codec'] or 'no audio stream'}",
        "",
        "## Audio loudness",
        "",
    ]
    if audio["status"] == "measured":
        for key, label, unit in (
            ("integrated_lufs", "Integrated loudness", "LUFS"),
            ("true_peak_dbtp", "True peak", "dBTP"),
            ("loudness_range_lu", "Loudness range", "LU"),
        ):
            value = audio.get(key)
            lines.append(f"- {label}: {value:.2f} {unit}" if value is not None
                         else f"- {label}: unavailable (signal may be silent)")
        lines.append(f"- Method: {audio['method']}")
    else:
        lines.append(f"- Status: {audio['status']} — {audio.get('reason', 'No details')}")
    lines.extend([
        "",
        "## Black-frame intervals",
        "",
        *_interval_lines(measured["black_frame_intervals"]),
        "",
        "## Silence intervals",
        "",
        *_interval_lines(measured["silence_intervals"]),
        "",
        "## Technical checks",
        "",
        f"- Overall technical checks: {'PASS' if report['verification']['passed'] else 'REVIEW'}",
    ])
    for key, value in report["verification"]["checks"].items():
        lines.append(f"- {key}: {'pass' if value else 'review'}")
    lines.extend([
        "",
        "## Frame contact sheet",
        "",
        f"![Frame contact sheet]({report['files']['contact_sheet_name']})",
        "",
        f"Image file: {report['files']['contact_sheet_name']}",
        "",
        "## Human review required",
        "",
        "**This report does not assess or certify visual quality.** The measurements establish only the technical properties listed above. A human must inspect the contact sheet and play the complete render at normal speed.",
        "",
        "Human review should check framing, visual continuity, edit intent, motion artifacts, colour, exposure, title/text legibility, audio intelligibility, sync perception, and whether black or silence intervals are editorially intentional.",
        "",
        "Metrics alone cannot establish that the edit is coherent, aesthetically successful, factually accurate, or suitable for delivery.",
        "",
    ])
    return "\n".join(lines)


def create_evidence_report(
    source: str | Path,
    *,
    output_dir: str | Path | None = None,
    samples: int = 16,
    columns: int = 4,
    contact_sheet_width: int = 320,
) -> dict[str, Any]:
    """Create JSON + Markdown evidence and a PNG contact sheet for a rendered file."""
    src = Path(source).expanduser().resolve()
    if not src.is_file():
        raise RenderError(f"Rendered output does not exist: {src}")
    destination_dir = (
        Path(output_dir).expanduser().resolve()
        if output_dir is not None
        else src.parent / f"{src.stem}.evidence"
    )
    if destination_dir == src or src in destination_dir.parents:
        raise RenderError("Evidence output directory cannot replace or contain the source file")
    destination_dir.mkdir(parents=True, exist_ok=True)

    measured = verify_output(src, require_audio=False)
    streams = measured["streams"]
    video_streams = [stream for stream in streams if stream["codec_type"] == "video"]
    audio_streams = [stream for stream in streams if stream["codec_type"] == "audio"]
    if not video_streams:
        raise RenderError("Evidence reports require a video stream")
    video = video_streams[0]
    audio_present = bool(audio_streams)
    contact_sheet = destination_dir / "frame-contact-sheet.png"
    _create_contact_sheet(
        src, contact_sheet, samples=samples, columns=columns,
        width=contact_sheet_width, duration_seconds=measured["duration_seconds"],
    )
    report: dict[str, Any] = {
        "schema_version": "1.0",
        "source": {"path": str(src), "size_bytes": src.stat().st_size},
        "measurements": {
            "duration_seconds": measured["duration_seconds"],
            "frame_rate": measured["frame_rate"],
            "frame_count": measured["frame_count"],
            "video": {
                "codec": video.get("codec_name"),
                "resolution": {"width": video.get("width"), "height": video.get("height")},
                "pixel_format": video.get("pix_fmt"),
            },
            "audio_codec": audio_streams[0].get("codec_name") if audio_present else None,
            "audio_loudness": _measure_loudness(src, audio_present),
            "black_frame_intervals": measured["black_frame_intervals"],
            "silence_intervals": measured["silence_intervals"],
            "detector_settings": {
                "blackdetect": "blackdetect=d=0.05:pix_th=0.10",
                "silencedetect": "silencedetect=n=-50dB:d=0.1",
            },
        },
        "verification": {
            "passed": measured["passed"],
            "checks": measured["checks"],
            "av_sync": measured["av_sync"],
        },
        "files": {
            "json": str(destination_dir / "verification.json"),
            "markdown": str(destination_dir / "verification.md"),
            "contact_sheet": str(contact_sheet),
            "contact_sheet_name": contact_sheet.name,
        },
        "human_review": {
            "required": True,
            "visual_quality_assessed": False,
            "statement": (
                "Metrics alone do not establish visual quality. A human must inspect "
                "the contact sheet and play the complete rendered output."
            ),
        },
    }
    json_path = destination_dir / "verification.json"
    markdown_path = destination_dir / "verification.md"
    json_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    markdown_path.write_text(_markdown(report), encoding="utf-8")
    return report
