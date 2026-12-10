import shutil
import subprocess

import pytest

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
needs_ffmpeg = pytest.mark.skipif(not FFMPEG or not FFPROBE, reason="FFmpeg/FFprobe not installed")


def _encode(path, *inputs, extra):
    command = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y"]
    for item in inputs:
        command += ["-f", "lavfi", "-i", item]
    subprocess.run(command + extra + [str(path)], check=True, capture_output=True)
    return path


@pytest.fixture
def clip(tmp_path):
    """6 s: black then white picture; loud tone then a tone 30 dB lower from 3 s."""
    return _encode(tmp_path / "clip.mp4", "color=c=black:s=160x90:r=10:d=3", "color=c=white:s=160x90:r=10:d=3",
                   "sine=frequency=440:sample_rate=16000:duration=3", "sine=frequency=440:sample_rate=16000:duration=3",
                   extra=["-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v];[2:a]volume=0dB[a1];[3:a]volume=-30dB[a2];"
                          "[a1][a2]concat=n=2:v=0:a=1[a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
                          "-pix_fmt", "yuv420p", "-c:a", "aac"])


@pytest.fixture
def silent_clip(tmp_path):
    return _encode(tmp_path / "silent.mp4", "testsrc=s=160x90:r=10:d=3",
                   extra=["-c:v", "libx264", "-pix_fmt", "yuv420p"])


@pytest.fixture
def audio_only(tmp_path):
    return _encode(tmp_path / "tone.wav", "sine=frequency=330:sample_rate=16000:duration=3", extra=[])
