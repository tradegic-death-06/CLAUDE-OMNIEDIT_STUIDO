"""Build a perception bundle for one video: contact sheets, audio pictures, measurements."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from media.probe import probe_media
from media.audio import analyze_audio
from media.scenes import detect_scenes

from . import audioviz, frames, transcript
from .errors import AnalysisError, PerceptionError

SCHEMA_VERSION = "1.0"
OWNED = ("sheets", "audio", "perception.json", "PERCEPTION.md")
LIMITATIONS = (
    "Contact sheets are still frames; motion between them, camera moves and rapid cuts are inferred, not seen.",
    "Waveform and spectrogram pictures show how sound is shaped, not what it means; voice acting and music mood are not judged.",
    "Speech is not transcribed here. Words appear only when a subtitle file is supplied.",
    "Loudness and level figures come from FFmpeg and are measured on the file as given.",
    "Scene change times come from a threshold on frame difference and can miss dissolves or flag flashes.",
)


def _prepare(out_dir: Path, overwrite: bool) -> None:
    if out_dir.exists():
        if not out_dir.is_dir():
            raise PerceptionError(f"Output path is not a directory: {out_dir}")
        existing = list(out_dir.iterdir())
        if existing and not overwrite:
            raise PerceptionError(f"Output directory is not empty: {out_dir} (use --overwrite)")
        for name in OWNED:
            target = out_dir / name
            if target.is_dir():
                shutil.rmtree(target)
            elif target.exists():
                target.unlink()
    out_dir.mkdir(parents=True, exist_ok=True)


def _sample(duration: float, scenes: list[float], *, every: float, max_frames: int,
            explicit: list[float] | None, start: float, end: float | None) -> tuple[list[float], list[str], float | None]:
    times, step = frames.plan_times(duration, every=every, max_frames=max_frames, start=start,
                                    end=end, explicit=explicit)
    reasons = ["requested" if explicit else "interval"] * len(times)
    if scenes and not explicit:
        # Keep the scene starts that fall in range, then drop interval frames within 40 percent of a step of one.
        extra = [min(t + 0.1, duration - 0.001) for t in scenes if start <= t < (end or duration)]
        guard = 0.4 * (step or every)
        kept = [(t, r) for t, r in zip(times, reasons) if all(abs(t - e) > guard for e in extra)]
        merged = sorted([(round(e, 3), "scene_start") for e in extra] + kept)
        if len(merged) > max_frames:
            merged = merged[:0] + sorted(merged, key=lambda x: (x[1] != "scene_start", x[0]))[:max_frames]
            merged.sort()
        times, reasons = [t for t, _ in merged], [r for _, r in merged]
    return times, reasons, step


def perceive(source: str | Path, out_dir: str | Path, *, every: float = 2.0, max_frames: int = 72,
             cols: int = 4, rows: int = 3, width: int = 400, explicit_times: list[float] | None = None,
             start: float = 0.0, end: float | None = None, use_scenes: bool = False,
             transcript_path: str | Path | None = None, include_frames: bool = True,
             include_audio: bool = True, overwrite: bool = False, timeout: float = 240.0) -> dict[str, Any]:
    """Write the bundle into ``out_dir`` and return the ``perception.json`` content."""
    video = Path(source)
    out = Path(out_dir)
    if not (1 <= cols <= 12 and 1 <= rows <= 12):
        raise PerceptionError("cols and rows must each be between 1 and 12")
    if not 64 <= width <= 1920:
        raise PerceptionError("width must be between 64 and 1920 pixels")
    if not 1 <= max_frames <= 400:
        raise PerceptionError("max_frames must be between 1 and 400")
    info = probe_media(video)
    duration = info.get("duration_seconds")
    cues = transcript.read_cues(transcript_path) if transcript_path else None
    if out.resolve() == video.resolve().parent and not overwrite and any(out.iterdir()):
        raise PerceptionError("Output directory is the input's folder; choose a separate folder")
    _prepare(out, overwrite)
    warnings: list[str] = []
    report: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION, "source": str(video.resolve()), "duration_seconds": duration,
        "container": info.get("format"), "video": (info["video_streams"] or [None])[0],
        "audio_stream": (info["audio_streams"] or [None])[0], "limitations": list(LIMITATIONS), "warnings": warnings}

    video_stream = report["video"]
    if include_frames and not video_stream:
        warnings.append("No video stream; contact sheets were skipped.")
        include_frames = False
    if include_frames:
        scene_times: list[float] = []
        if use_scenes:
            try:
                found = detect_scenes(video)
                scene_times = [c["time_seconds"] for c in found["cuts"]]
                report["scene_cuts"] = found["cuts"]
            except AnalysisError as exc:
                warnings.append(f"Scene detection skipped: {exc}")
        times, reasons, step = _sample(duration, scene_times, every=every, max_frames=max_frames,
                                       explicit=explicit_times, start=start, end=end)
        ratio = (video_stream.get("height") or 9) / (video_stream.get("width") or 16)
        height = max(2, round(width * ratio / 2) * 2)
        font = frames.find_font()
        if font is None:
            warnings.append("No font file found; frames carry no time label. Use the time listed for each cell.")
        sheets = frames.make_sheets(video, times, reasons, out / "sheets", cols=cols, rows=rows, width=width,
                                    height=height, font=font, timeout=timeout)
        if cues is not None:
            for sheet in sheets:
                sheet["subtitles"] = transcript.cues_for_sheet(cues, sheet["start_seconds"], sheet["end_seconds"])
        report["frames"] = {"requested_every_seconds": every, "effective_every_seconds": step,
                            "frame_count": len(times), "cell_size": {"width": width, "height": height},
                            "labels_drawn": font is not None, "sheets": sheets}
    if include_audio and not info["audio_streams"]:
        warnings.append("No audio stream; audio pictures and measurements were skipped.")
        include_audio = False
    if include_audio:
        wave = out / "audio" / "waveform.png"
        audioviz.waveform(video, wave, timeout=timeout)
        timeline = audioviz.level_timeline(video, duration, timeout=timeout)
        signal = analyze_audio(video)
        report["audio"] = {
            "available": True, "waveform": "audio/waveform.png",
            "spectrograms": audioviz.spectrograms(video, duration, out / "audio", timeout=timeout),
            "loudness": audioviz.loudness(video, timeout=timeout),
            "rms_dbfs": signal["rms_dbfs"], "peak_dbfs": signal["peak_dbfs"],
            "clipped_sample_ratio": signal["clipped_sample_ratio"],
            "silence_regions": signal["silence_regions"], "onset_count": signal["onset_count"],
            "tempo_estimate_bpm": signal["tempo_estimate_bpm"],
            "level_timeline": timeline, "level_jumps": audioviz.level_jumps(timeline)}
    if cues is not None:
        report["subtitles"] = {"cue_count": len(cues), "cues": cues}
    (out / "perception.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out / "PERCEPTION.md").write_text(reading_guide(report), encoding="utf-8")
    return report


def reading_guide(report: dict[str, Any]) -> str:
    """Markdown that says which file to open first and what to look for."""
    lines = ["# How to read this bundle", "",
             f"Source `{report['source']}`, {report['duration_seconds']:.2f} s.", "",
             "1. Open `perception.json` for the numbers; open the pictures below in this order.", ""]
    frames_info = report.get("frames")
    if frames_info:
        lines.append(f"2. Contact sheets ({frames_info['frame_count']} frames, one every "
                     f"{frames_info['effective_every_seconds']} s):" if frames_info["effective_every_seconds"]
                     else f"2. Contact sheets ({frames_info['frame_count']} requested frames):")
        for sheet in frames_info["sheets"]:
            lines.append(f"   - `{sheet['file']}`: {sheet['start_seconds']:.2f} s to {sheet['end_seconds']:.2f} s, "
                         f"{sheet['columns']} columns, read left to right then down.")
        lines.append("")
    audio = report.get("audio")
    if audio:
        loud = audio["loudness"]
        lines += ["3. Sound:", f"   - `{audio['waveform']}` whole soundtrack as one picture.",
                  *[f"   - `{s['file']}` {s['start_seconds']:.0f} s to {s['end_seconds']:.0f} s." for s in audio["spectrograms"]],
                  f"   - Integrated loudness {loud['integrated_lufs']} LUFS, range {loud['loudness_range_lu']} LU, "
                  f"true peak {loud['true_peak_dbtp']} dBTP.",
                  f"   - {len(audio['level_jumps'])} level jump(s) of 6 dB or more and "
                  f"{len(audio['silence_regions'])} silent region(s) are listed in `perception.json`.", ""]
    if report.get("subtitles"):
        lines += [f"4. {report['subtitles']['cue_count']} subtitle cues are attached to each sheet.", ""]
    lines += ["## Limits", *[f"- {item}" for item in report["limitations"]]]
    if report["warnings"]:
        lines += ["", "## Warnings", *[f"- {w}" for w in report["warnings"]]]
    return "\n".join(lines) + "\n"
