"""Subprocess helpers with bounded execution and no shell interpolation."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Sequence

from .errors import DependencyError, RenderError


def binary(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise DependencyError(f"{name} is required and must be available on PATH")
    return found


def run(args: Sequence[str], *, timeout: float = 3600) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(list(args), capture_output=True, text=True,
                                encoding="utf-8", errors="replace",
                                timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise RenderError(f"Command timed out after {timeout:g}s: {args[0]}") from exc
    except OSError as exc:
        raise RenderError(f"Could not execute {args[0]}: {exc}") from exc
    if result.returncode:
        raise RenderError(f"Command failed ({result.returncode}): {result.stderr[-4000:]}")
    return result


def ensure_new_output(path: str | Path, inputs: Sequence[str | Path]) -> Path:
    output = Path(path).expanduser().resolve()
    source_paths = {Path(item).expanduser().resolve() for item in inputs}
    if output in source_paths:
        raise RenderError("Refusing to overwrite source media")
    if output.exists():
        raise RenderError(f"Output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    return output
