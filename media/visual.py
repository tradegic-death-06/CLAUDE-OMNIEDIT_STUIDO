"""Optional OpenCV visual sampling and frame-level appearance metrics."""
from __future__ import annotations
from pathlib import Path
from typing import Any
import math
from .errors import DependencyError, AnalysisError

def analyze_visual(path: str | Path, *, interval_seconds: float = 1.0,
                   max_frames: int = 600) -> dict[str, Any]:
    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise DependencyError("Visual analysis requires optional dependencies: pip install 'omniedit-media[vision]'") from exc
    if not math.isfinite(interval_seconds) or interval_seconds <= 0 or isinstance(max_frames, bool) or not isinstance(max_frames, int) or max_frames < 1:
        raise ValueError("interval_seconds must be finite and positive; max_frames must be a positive integer")
    if not Path(path).is_file():
        raise AnalysisError(f"Media file does not exist: {path}")
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise AnalysisError(f"OpenCV could not open video: {path}")
    fps = capture.get(cv2.CAP_PROP_FPS)
    frame_count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
    duration = frame_count / fps if fps > 0 and frame_count > 0 else None
    rows = []
    index = 0
    next_time = 0.0
    try:
        while len(rows) < max_frames:
            ok, frame = capture.read()
            if not ok:
                break
            timestamp = index / fps if fps > 0 else None
            index += 1
            if timestamp is None or timestamp + 1e-9 < next_time:
                continue
            small = cv2.resize(frame, (min(160, frame.shape[1]), min(90, frame.shape[0])))
            lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB)
            luminance = lab[:, :, 0].astype("float32") / 255.0
            hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
            hist = cv2.calcHist([hsv], [0], None, [12], [0, 180]).flatten()
            hist = hist / max(float(hist.sum()), 1.0)
            rows.append({
                "time_seconds": round(timestamp, 4),
                "mean_luminance": round(float(luminance.mean()), 6),
                "luminance_stddev": round(float(luminance.std()), 6),
                "saturation_mean": round(float(hsv[:, :, 1].mean()) / 255.0, 6),
                "hue_histogram_12": [round(float(x), 6) for x in hist],
                "frame_width": int(frame.shape[1]),
                "frame_height": int(frame.shape[0])
            })
            next_time += interval_seconds
    finally:
        capture.release()
    return {
        "available": True, "method": "opencv_sampled_frame_metrics",
        "duration_seconds": duration, "sample_interval_seconds": interval_seconds,
        "sample_count": len(rows), "samples": rows,
        "limitations": [
            "Metrics describe sampled pixels only; no objects, people, actions or semantics are recognized.",
            "Hue histograms and luminance are coarse descriptors and do not establish a visual match.",
            "Sampling may miss brief events between frames."
        ]
    }
