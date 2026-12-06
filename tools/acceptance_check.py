#!/usr/bin/env python3
"""Run clean-checkout validation, every package test suite, and a small render verification."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, Iterable

ROOT = Path(__file__).resolve().parents[1]


def _test_environment(root: Path, extra_paths: Iterable[Path] = ()) -> dict[str, str]:
    env = os.environ.copy()
    paths = [
        root / "tools",
        root / "common" / "src",
        root / "brain" / "src",
        root / "render" / "src",
        *extra_paths,
    ]
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = os.pathsep.join(
        [str(path) for path in paths if path.exists()] + ([existing] if existing else [])
    )
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def package_test_steps(root: Path = ROOT) -> list[tuple[str, list[str], dict[str, str]]]:
    """Build one pytest step for every shared and catalogued package."""
    root = Path(root).resolve()
    catalog = json.loads((root / "skill-catalog.json").read_text(encoding="utf-8"))
    packages: list[tuple[str, Path, list[Path]]] = [
        ("tools", root / "tools", []),
        ("common", root / "common" / "tests", []),
        ("media", root / "media" / "tests", []),
        ("brain", root / "brain" / "tests", []),
        ("render", root / "render" / "tests", []),
    ]
    for entry in catalog.get("skills", []):
        skill_dir = root / entry["path"]
        packages.append((
            str(entry["name"]),
            skill_dir / "tests",
            [skill_dir, skill_dir / "scripts", skill_dir / "src"],
        ))
    steps = []
    for label, test_dir, extra_paths in packages:
        if not test_dir.is_dir() or not any(test_dir.glob("test_*.py")):
            raise FileNotFoundError(f"{label}: no tests/test_*.py package suite")
        steps.append((
            f"{label} unit tests",
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(test_dir)],
            _test_environment(root, extra_paths),
        ))
    return steps


def run_steps(
    root: Path,
    steps: Iterable[tuple[str, list[str], dict[str, str]]],
    *,
    runner: Callable = subprocess.run,
    output=None,
    error=None,
) -> bool:
    """Run ordered commands, print one status line each, and stop at first failure."""
    import sys as _sys

    output = output or _sys.stdout
    error = error or _sys.stderr
    for label, command, env in steps:
        try:
            result = runner(
                command, cwd=root, env=env, capture_output=True, text=True, check=False
            )
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"FAIL {label} ({exc})", file=output)
            return False
        if result.returncode:
            print(f"FAIL {label} (exit {result.returncode})", file=output)
            detail = (result.stdout or "") + (result.stderr or "")
            if detail.strip():
                print(detail.rstrip(), file=error)
            return False
        print(f"PASS {label}", file=output)
    return True


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    root = args.root.resolve()

    initial_steps = [
        ("validate_skills.py", [sys.executable, str(root / "tools" / "validate_skills.py")],
         _test_environment(root)),
        ("lint_skill_quality.py", [sys.executable, str(root / "tools" / "lint_skill_quality.py")],
         _test_environment(root)),
    ]
    try:
        initial_steps.extend(package_test_steps(root))
    except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
        print(f"FAIL package test discovery ({exc})")
        return 1
    if not run_steps(root, initial_steps):
        return 1

    ffmpeg = shutil.which("ffmpeg")
    renderer = shutil.which("omniedit-render")
    if not ffmpeg:
        print("FAIL FFmpeg executable (not found on PATH)")
        return 1
    print("PASS FFmpeg executable")
    if not renderer:
        print("FAIL omniedit-render executable (not found on PATH)")
        return 1
    print("PASS omniedit-render executable")

    with tempfile.TemporaryDirectory(prefix="omniedit-acceptance-") as temporary:
        work = Path(temporary)
        video = work / "acceptance-test.mp4"
        report_dir = work / "evidence"
        render_steps = [
            ("FFmpeg test video", [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24",
                "-f", "lavfi", "-i", "sine=frequency=1000:sample_rate=48000",
                "-t", "2", "-shortest", "-pix_fmt", "yuv420p",
                "-c:v", "mpeg4", "-q:v", "5", "-c:a", "aac", str(video),
            ], os.environ.copy()),
            ("omniedit-render verify", [renderer, "verify", str(video)], os.environ.copy()),
            ("omniedit-render evidence", [
                renderer, "evidence", str(video), "--output-dir", str(report_dir),
                "--samples", "4", "--columns", "2",
            ], os.environ.copy()),
        ]
        if not run_steps(root, render_steps):
            return 1
        artifacts = [
            report_dir / "verification.json",
            report_dir / "verification.md",
            report_dir / "frame-contact-sheet.png",
        ]
        missing = [path.name for path in artifacts if not path.is_file() or path.stat().st_size == 0]
        if missing:
            print("FAIL evidence artifacts (missing or empty: " + ", ".join(missing) + ")")
            return 1
        print("PASS evidence artifacts")
    print("ACCEPTANCE CHECK PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
