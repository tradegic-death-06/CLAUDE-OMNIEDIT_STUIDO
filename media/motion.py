"""Optional optical-flow magnitude estimates from sampled video frames."""
from __future__ import annotations
from pathlib import Path
import math
from .errors import DependencyError, AnalysisError

def analyze_motion(path: str | Path, *, interval_seconds: float = 0.25,
                   max_pairs: int = 1200) -> dict:
    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise DependencyError("Motion analysis requires optional dependencies: pip install 'omniedit-media[vision]'") from exc
    if not math.isfinite(interval_seconds) or interval_seconds <= 0 or isinstance(max_pairs, bool) or not isinstance(max_pairs, int) or max_pairs < 1:
        raise ValueError("interval_seconds must be finite and positive; max_pairs must be a positive integer")
    if not Path(path).is_file():
        raise AnalysisError(f"Media file does not exist: {path}")
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise AnalysisError(f"OpenCV could not open video: {path}")
    fps = capture.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        capture.release()
        raise AnalysisError("Video frame rate is unavailable")
    step = max(1, round(fps * interval_seconds))
    rows = []
    previous = None
    frame_index = 0
    try:
        while len(rows) < max_pairs:
            ok, frame = capture.read()
            if not ok:
                break
            if frame_index % step:
                frame_index += 1
                continue
            gray = cv2.cvtColor(cv2.resize(frame, (320, 180)), cv2.COLOR_BGR2GRAY)
            if previous is not None:
                flow = cv2.calcOpticalFlowFarneback(previous, gray, None, 0.5, 3, 15, 3, 5, 1.2, 0)
                magnitude, angle = cv2.cartToPolar(flow[..., 0], flow[..., 1])
                mean_sin = float(np.sin(angle).mean())
                mean_cos = float(np.cos(angle).mean())
                rows.append({
                    "time_seconds": round(frame_index / fps, 4),
                    "mean_magnitude_px": round(float(magnitude.mean()), 6),
                    "p95_magnitude_px": round(float(np.percentile(magnitude, 95)), 6),
                    "mean_direction_degrees": round(float(np.degrees(np.arctan2(mean_sin, mean_cos))), 4)
                })
            previous = gray
            frame_index += 1
    finally:
        capture.release()
    return {
        "available": True, "method": "farneback_optical_flow",
        "sample_interval_seconds": interval_seconds, "sample_count": len(rows),
        "samples": rows,
        "limitations": [
            "Optical flow measures apparent pixel motion, not object identity or action meaning.",
            "Camera movement, zoom, parallax, cuts, motion blur and lighting changes affect estimates.",
            "Action phase is not inferred; an editor must annotate action semantics."
        ]
    }
