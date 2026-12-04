"""Windowed audio signal measurements using an FFmpeg mono PCM decode."""
from __future__ import annotations
import array
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from .errors import AnalysisError, DependencyError

def analyze_audio(path, *, sample_rate=8000, window_seconds=0.02,
                  silence_threshold_db=-48.0, clipping_threshold=0.999,
                  timeout=240.0, executable="ffmpeg"):
    source = Path(path)
    if not source.is_file():
        raise AnalysisError(f"Media file does not exist: {source}")
    if not 2000 <= sample_rate <= 48000:
        raise ValueError("sample_rate must be between 2000 and 48000")
    if window_seconds <= 0 or not math.isfinite(window_seconds):
        raise ValueError("window_seconds must be positive and finite")
    if not math.isfinite(silence_threshold_db):
        raise ValueError("silence_threshold_db must be finite")
    if not 0 < clipping_threshold <= 1:
        raise ValueError("clipping_threshold must be in (0, 1]")
    if timeout <= 0 or not math.isfinite(timeout):
        raise ValueError("timeout must be positive and finite")
    binary = shutil.which(executable)
    if not binary:
        raise DependencyError(f"{executable} was not found; install FFmpeg")
    command = [binary, "-hide_banner", "-v", "error", "-i", str(source),
               "-map", "0:a:0", "-vn", "-ac", "1", "-ar", str(sample_rate),
               "-f", "f32le", "pipe:1"]
    window_size = max(1, round(sample_rate * window_seconds))
    rms_windows, peak_windows, window_counts = [], [], []
    clipped = total = 0
    sum_squares = 0.0
    pending = b""
    current = []
    try:
        with tempfile.TemporaryFile() as pcm:
            try:
                result = subprocess.run(command, stdout=pcm, stderr=subprocess.PIPE,
                                         timeout=timeout, check=False)
            except subprocess.TimeoutExpired as exc:
                raise AnalysisError(f"Audio decode exceeded {timeout:g}s") from exc
            if result.returncode:
                detail = result.stderr.decode("utf-8", "replace") if result.stderr else ""
                raise AnalysisError(f"FFmpeg audio decode failed: {detail.strip()[-1500:]}")
            pcm.seek(0)
            while True:
                chunk = pcm.read(4 * 65536)
                if not chunk:
                    break
                chunk = pending + chunk
                usable = len(chunk) - len(chunk) % 4
                pending = chunk[usable:]
                values = array.array("f")
                values.frombytes(chunk[:usable])
                if sys.byteorder != "little":
                    values.byteswap()
                for raw in values:
                    value = float(raw)
                    magnitude = abs(value)
                    clipped += magnitude >= clipping_threshold
                    total += 1
                    sum_squares += value * value
                    current.append(value)
                    if len(current) == window_size:
                        rms_windows.append(math.sqrt(sum(x*x for x in current) / len(current)))
                        peak_windows.append(max(abs(x) for x in current))
                        window_counts.append(len(current))
                        current.clear()
            if pending:
                raise AnalysisError("FFmpeg produced truncated float PCM data")
            if current:
                rms_windows.append(math.sqrt(sum(x*x for x in current) / len(current)))
                peak_windows.append(max(abs(x) for x in current))
                window_counts.append(len(current))
    except OSError as exc:
        raise AnalysisError(f"Audio decode failed: {exc}") from exc
    if total == 0:
        raise AnalysisError("No decodable audio samples found")
    rms = math.sqrt(sum_squares / total)
    peak = max(peak_windows, default=0.0)
    silence, start = [], None
    for index, value in enumerate(rms_windows):
        silent = _db(value) <= silence_threshold_db
        if silent and start is None:
            start = index
        elif not silent and start is not None:
            silence.append(_silence(start, index, window_seconds))
            start = None
    if start is not None:
        silence.append(_silence(start, len(rms_windows), window_seconds))
    onset = [max(0.0, rms_windows[i] - rms_windows[i-1]) for i in range(1, len(rms_windows))]
    onset_count = _count_onsets(onset)
    return {
        "available": True, "duration_seconds": total / sample_rate,
        "sample_rate": sample_rate, "channels_analyzed": 1,
        "window_seconds": window_seconds, "rms": round(rms, 8),
        "rms_dbfs": round(_db(rms), 3), "peak": round(peak, 8),
        "peak_dbfs": round(_db(peak), 3), "clipped_samples": clipped,
        "clipped_sample_ratio": round(clipped / total, 8),
        "clipping_threshold": clipping_threshold,
        "silence_threshold_dbfs": silence_threshold_db,
        "silence_regions": [x for x in silence if x["duration_seconds"] >= 0.10],
        "onset_count": onset_count,
        "tempo_estimate_bpm": _tempo(onset, window_seconds),
        "limitations": [
            "RMS and peak are measured on a mono downmix; channel-specific peaks can differ.",
            "Clipping is threshold-based sample detection, not reconstruction of clipped source audio.",
            "Onsets are energy increases and may include impacts, consonants or noise.",
            "Tempo is a rough periodicity estimate; speech, rubato, syncopation and half/double-time ambiguity are not resolved."
        ]
    }

def _db(value):
    return 20 * math.log10(max(value, 1e-12))

def _silence(start, end, window):
    return {"start_seconds": round(start*window, 4), "end_seconds": round(end*window, 4),
            "duration_seconds": round((end-start)*window, 4)}

def _count_onsets(onset):
    if len(onset) < 3:
        return 0
    peak = max(onset, default=0.0)
    if peak <= 1e-9:
        return 0
    threshold = max(1e-4, peak * 0.20)
    return sum(1 for i in range(1, len(onset)-1)
               if onset[i] >= threshold and onset[i] > onset[i-1] and onset[i] >= onset[i+1])

def _tempo(onset, window):
    if len(onset) < 100 or max(onset, default=0) <= 1e-9:
        return None
    mean = sum(onset) / len(onset)
    signal = [x-mean for x in onset]
    lo, hi = max(1, round(60/(200*window))), min(len(signal)//2, round(60/(60*window)))
    if hi <= lo:
        return None
    scores = [(sum(signal[i]*signal[i-lag] for i in range(lag, len(signal))), lag)
              for lag in range(lo, hi+1)]
    score, lag = max(scores, default=(0, 0))
    return round(60/(lag*window), 2) if score > 0 and lag else None
