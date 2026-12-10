"""Small FFmpeg runner shared by the frame and audio modules."""
from __future__ import annotations

import shutil
import subprocess

from .errors import AnalysisError, DependencyError


def binary(name: str) -> str:
    """Return the path of an FFmpeg tool or raise :class:`DependencyError`."""
    path = shutil.which(name)
    if not path:
        raise DependencyError(f"{name} was not found; install FFmpeg and ensure it is on PATH")
    return path


def run(args: list[str], *, timeout: float = 180.0, what: str = "FFmpeg") -> str:
    """Run ``ffmpeg`` with ``args`` and return stderr; raise AnalysisError on failure."""
    command = [binary("ffmpeg"), "-hide_banner", "-nostats", "-y", *args]
    try:
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise AnalysisError(f"{what} exceeded {timeout:g}s") from exc
    except OSError as exc:
        raise AnalysisError(f"Could not start FFmpeg: {exc}") from exc
    if result.returncode:
        raise AnalysisError(f"{what} failed: {result.stderr.strip()[-1500:]}")
    return result.stderr
