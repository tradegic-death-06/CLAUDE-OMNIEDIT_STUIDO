"""Measure audio and optional face evidence on both sides of supplied cut times."""
from __future__ import annotations

import argparse
import array
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from .errors import AnalysisError, DependencyError, MediaError
from .probe import probe_media

_SAMPLE_RATE = 48_000
_BLOCK_SAMPLES = _SAMPLE_RATE // 50  # 20 ms


def _finite_positive(value: float, name: str) -> float:
    if isinstance(value, bool) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a positive finite number")
    return float(value)


def _read_cuts(path: Path, *, duration: float, window: float) -> list[dict[str, Any]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read cuts JSON: {exc}") from exc
    if not isinstance(payload, dict) or set(payload) != {"cuts"}:
        raise ValueError("cuts.json must be an object containing only the 'cuts' key")
    rows = payload["cuts"]
    if not isinstance(rows, list):
        raise ValueError("'cuts' must be an array")
    seen_ids: set[str] = set()
    previous = -math.inf
    validated = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != {"id", "time"}:
            raise ValueError(f"cuts[{index}] must contain only 'id' and 'time'")
        cut_id, timestamp = row["id"], row["time"]
        if not isinstance(cut_id, str) or not cut_id.strip():
            raise ValueError(f"cuts[{index}].id must be a non-empty string")
        if cut_id in seen_ids:
            raise ValueError(f"Duplicate cut id: {cut_id!r}")
        if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)) or not math.isfinite(timestamp):
            raise ValueError(f"cuts[{index}].time must be a finite number of seconds")
        timestamp = float(timestamp)
        if timestamp <= previous:
            raise ValueError("Cut times must be strictly increasing")
        if timestamp < window or timestamp > duration - window:
            raise ValueError(
                f"Cut {cut_id!r} at {timestamp:g}s must be at least {window:g}s "
                f"from the start and end of the {duration:g}s video"
            )
        seen_ids.add(cut_id)
        previous = timestamp
        validated.append({"id": cut_id, "time": timestamp})
    return validated


def _dbfs(rms: float) -> float:
    return 20.0 * math.log10(max(rms, 1e-12))


def _rms(samples: array.array, start: int = 0, end: int | None = None) -> float:
    stop = len(samples) if end is None else min(end, len(samples))
    if start >= stop:
        return 0.0
    return math.sqrt(sum(float(samples[i]) ** 2 for i in range(start, stop)) / (stop - start))


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile / 100.0
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def _blocks(samples: array.array) -> list[tuple[float, float]]:
    result = []
    for start in range(0, len(samples), _BLOCK_SAMPLES):
        end = min(start + _BLOCK_SAMPLES, len(samples))
        result.append((_rms(samples, start, end), (end - start) / _SAMPLE_RATE))
    return result


def _decode_audio(path: Path, start: float, duration: float, *, timeout: float = 120.0) -> array.array:
    executable = shutil.which("ffmpeg")
    if not executable:
        raise DependencyError("ffmpeg was not found; install FFmpeg and ensure it is on PATH")
    command = [
        executable, "-hide_banner", "-nostdin", "-v", "error", "-i", str(path),
        "-ss", f"{start:.9f}", "-t", f"{duration:.9f}", "-map", "0:a:0",
        "-vn", "-ac", "1", "-ar", str(_SAMPLE_RATE), "-f", "f32le", "pipe:1",
    ]
    try:
        with tempfile.TemporaryFile() as decoded:
            result = subprocess.run(command, stdout=decoded, stderr=subprocess.PIPE,
                                    timeout=timeout, check=False)
            if result.returncode:
                detail = result.stderr.decode("utf-8", "replace") if result.stderr else ""
                raise AnalysisError(f"FFmpeg audio decode failed: {detail.strip()[-1500:]}")
            decoded.seek(0)
            raw = decoded.read()
    except subprocess.TimeoutExpired as exc:
        raise AnalysisError(f"Audio measurement decode exceeded {timeout:g}s") from exc
    except OSError as exc:
        raise AnalysisError(f"Could not decode audio: {exc}") from exc
    if len(raw) % 4:
        raise AnalysisError("FFmpeg produced truncated float PCM data")
    samples = array.array("f")
    samples.frombytes(raw)
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


def _measure_audio_side(samples: array.array, *, window: float, tone_window: float,
                        side: str) -> dict[str, Any]:
    window_count = round(window * _SAMPLE_RATE)
    tone_count = round(tone_window * _SAMPLE_RATE)
    if side == "tail":
        level_samples = samples[max(0, len(samples) - window_count):]
        tone_samples = samples[max(0, len(samples) - tone_count):]
    else:
        level_samples = samples[:window_count]
        tone_samples = samples[:tone_count]
    blocks = _blocks(tone_samples)
    block_levels = [_dbfs(rms) for rms, _ in blocks]
    room_tone = _percentile(block_levels, 10.0)
    threshold = room_tone + 6.0
    ordered = list(reversed(blocks)) if side == "tail" else blocks
    silence = 0.0
    for rms, block_duration in ordered:
        if _dbfs(rms) > threshold:
            break
        silence += block_duration
    silence = min(tone_window, silence)

    near_cut = _blocks(level_samples)
    has_step = any(abs(_dbfs(right[0]) - _dbfs(left[0])) >= 12.0
                   for left, right in zip(near_cut, near_cut[1:]))
    result: dict[str, Any] = {
        "level_db": round(_dbfs(_rms(level_samples)), 1),
        "room_tone_db": round(room_tone, 1),
        "silence_s": round(silence, 3),
    }
    if silence >= 0.08:
        result["state"] = "pause"
    elif has_step:
        result["state"] = "noise"
    return result


def _frame_rate(stream: dict[str, Any]) -> float | None:
    for key in ("avg_frame_rate", "r_frame_rate"):
        raw = stream.get(key)
        try:
            numerator, denominator = str(raw).split("/", 1)
            rate = float(numerator) / float(denominator)
            if math.isfinite(rate) and rate > 0:
                return rate
        except (TypeError, ValueError, ZeroDivisionError):
            continue
    return None


def _face_subjects(path: Path, cuts: list[dict[str, Any]], fps: float,
                   width: int, warnings: list[str]) -> list[dict[str, Any]]:
    try:
        import cv2
        # Some partially installed or stub OpenCV modules import successfully but
        # do not expose the video/cascade APIs required by this optional feature.
        required = ("CascadeClassifier", "VideoCapture", "cvtColor",
                    "CAP_PROP_POS_FRAMES", "COLOR_BGR2GRAY", "data")
        if any(not hasattr(cv2, name) for name in required):
            raise ImportError("OpenCV module lacks required face-detection APIs")
        cascade_path = str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
        detector = cv2.CascadeClassifier(cascade_path)
    except (ImportError, AttributeError, OSError) as exc:
        warnings.append(f"OpenCV unavailable; face subjects are null ({exc})")
        return [{"tail": None, "head": None} for _ in cuts]
    if detector.empty():
        warnings.append("OpenCV Haar face cascade unavailable; face subjects are null")
        return [{"tail": None, "head": None} for _ in cuts]

    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        warnings.append("OpenCV could not open video; face subjects are null")
        return [{"tail": None, "head": None} for _ in cuts]

    def detect(timestamp: float, side: str) -> dict[str, float] | None:
        frame_index = (max(0, math.ceil(timestamp * fps - 1e-9) - 1)
                       if side == "tail" else max(0, math.ceil(timestamp * fps - 1e-9)))
        capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
        ok, frame = capture.read()
        if not ok or frame is None:
            return None
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5,
                                          minSize=(20, 20))
        if len(faces) == 0:
            return None
        x, y, face_width, face_height = max(faces, key=lambda item: int(item[2]) * int(item[3]))
        frame_height, frame_width = frame.shape[:2]
        return {
            "cx": round((float(x) + float(face_width) / 2.0) / frame_width, 6),
            "cy": round((float(y) + float(face_height) / 2.0) / frame_height, 6),
            "height": round(float(face_height) / frame_height, 6),
        }

    results = []
    try:
        for cut in cuts:
            results.append({
                "tail": detect(cut["time"], "tail"),
                "head": detect(cut["time"], "head"),
            })
    finally:
        capture.release()
    return results


def measure_cuts(video: str | Path, cuts_path: str | Path, *, window: float = 0.25,
                 tone_window: float = 0.5) -> dict[str, Any]:
    source = Path(video)
    if not source.is_file():
        raise AnalysisError(f"Video file does not exist: {source}")
    window = _finite_positive(window, "window")
    tone_window = _finite_positive(tone_window, "tone-window")
    probe = probe_media(source)
    video_streams = probe["video_streams"]
    if not video_streams:
        raise AnalysisError("Input has no video stream")
    duration = probe.get("duration_seconds")
    if duration is None or duration <= 0:
        raise AnalysisError("FFprobe did not report a valid video duration")
    cuts = _read_cuts(Path(cuts_path), duration=duration, window=window)
    stream = video_streams[0]
    fps = _frame_rate(stream)
    width, height = stream.get("width"), stream.get("height")
    if not fps or not width or not height:
        raise AnalysisError("FFprobe did not report valid video frame dimensions and frame rate")

    warnings: list[str] = []
    audio_available = bool(probe["audio_streams"])
    if not audio_available:
        warnings.append("No audio stream; audio measurements are null")

    subjects = _face_subjects(source, cuts, fps, int(width), warnings)
    measured = []
    for index, cut in enumerate(cuts):
        if audio_available:
            decode_window = max(window, tone_window)
            tail_duration = min(decode_window, cut["time"])
            head_duration = min(decode_window, duration - cut["time"])
            tail_samples = _decode_audio(source, cut["time"] - tail_duration,
                                         tail_duration)
            head_samples = _decode_audio(source, cut["time"], head_duration)
            tail = _measure_audio_side(tail_samples, window=window,
                                       tone_window=tone_window, side="tail")
            head = _measure_audio_side(head_samples, window=window,
                                       tone_window=tone_window, side="head")
        else:
            tail = {"level_db": None, "room_tone_db": None, "silence_s": None}
            head = {"level_db": None, "room_tone_db": None, "silence_s": None}
        for side in ("tail", "head"):
            tail_or_head = tail if side == "tail" else head
            tail_or_head["subject"] = subjects[index][side]
            tail_or_head["subject_kind"] = "face"
        measured.append({"id": cut["id"], "time": cut["time"],
                         "tail": tail, "head": head})

    return {
        "frame": {"fps": round(fps, 6), "width": int(width), "height": int(height)},
        "cuts": measured,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Measure audio and face evidence around edit cuts")
    parser.add_argument("video", type=Path)
    parser.add_argument("--cuts", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--window", type=float, default=0.25)
    parser.add_argument("--tone-window", type=float, default=0.5)
    args = parser.parse_args(argv)
    try:
        if args.video.resolve() == args.output.resolve():
            raise ValueError("Output path must not overwrite the source video")
        result = measure_cuts(args.video, args.cuts, window=args.window,
                              tone_window=args.tone_window)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n",
                               encoding="utf-8")
    except (MediaError, ValueError, OSError) as exc:
        print(f"omniedit-media measure-cuts: {exc}", file=sys.stderr)
        return 2
    print(f"Cut measurements written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
