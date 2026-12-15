import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def vstream(**kw):
    s = {"codec_type": "video", "codec_name": "h264", "width": 1920, "height": 1080, "pix_fmt": "yuv420p",
         "avg_frame_rate": "25/1", "r_frame_rate": "25/1", "field_order": "progressive", "sample_aspect_ratio": "1:1",
         "color_range": "tv", "color_space": "bt709", "color_primaries": "bt709", "color_transfer": "bt709"}
    s.update(kw)
    return s


def astream(**kw):
    s = {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000", "channels": 2}
    s.update(kw)
    return s


def meta(video=None, audio=None, duration="4.0", extra=None):
    streams = [x for x in (video, audio) if x] + list(extra or [])
    return {"format": {"duration": duration, "format_name": "mov,mp4"}, "streams": streams}


def item(path="a.mp4", kind="video", probe=None, size=100, **kw):
    d = {"path": path, "kind": kind, "size_bytes": size}
    if probe is not None:
        d["probe"] = probe
    d.update(kw)
    return d


needs_ffmpeg = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed")


def make_clip(path, size="320x180", rate=25, audio=True, seconds=1, pix="yuv420p", extra=()):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=size={size}:rate={rate}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000"]
    cmd += ["-t", str(seconds), "-pix_fmt", pix, *extra]
    if audio:
        cmd += ["-shortest"]
    subprocess.run(cmd + [str(path)], check=True)
from pathlib import Path
ROOT_DIR = Path(__file__).resolve().parents[1]
