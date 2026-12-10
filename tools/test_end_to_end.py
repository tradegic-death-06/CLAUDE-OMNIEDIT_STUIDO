"""One documented happy path through every tool: inspect, evidence, retrieve, validate, render, verify, review.

A passing render is only a technical pass. The last assertions also check that the finished
file really contains both source clips in the right order, which a duration check alone cannot show.
"""
from __future__ import annotations

import json
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FFMPEG, FFPROBE = shutil.which("ffmpeg"), shutil.which("ffprobe")
TOOLS = {name: shutil.which(name) for name in ("omniedit-skills", "omniedit-edl", "omniedit-render", "media-annotate")}
pytestmark = pytest.mark.skipif(not FFMPEG or not FFPROBE or not all(TOOLS.values()),
                                reason="FFmpeg and the omniedit command-line tools must be installed")


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(a) for a in args], capture_output=True, text=True, check=True, timeout=300)


def make_clip(path: Path, frequency: int, colour: str) -> Path:
    run(FFMPEG, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", f"color=c={colour}:s=320x180:r=25:d=2",
        "-f", "lavfi", "-i", f"sine=frequency={frequency}:sample_rate=48000:duration=2",
        "-c:v", "libx264", "-g", "25", "-c:a", "aac", "-shortest", path)
    return path


def tone_frequency(path: Path, start: float) -> float:
    pcm = subprocess.run([FFMPEG, "-nostdin", "-v", "error", "-ss", str(start), "-t", "0.5", "-i", str(path),
                          "-vn", "-ac", "1", "-ar", "48000", "-f", "s16le", "pipe:1"],
                         capture_output=True, check=True).stdout
    samples = struct.unpack("<" + "h" * (len(pcm) // 2), pcm[: len(pcm) // 2 * 2])
    crossings = sum(1 for a, b in zip(samples, samples[1:]) if a <= 0 < b)
    return crossings / (len(samples) / 48000)


def test_inspect_retrieve_validate_render_verify_and_review(tmp_path):
    a, b = make_clip(tmp_path / "a.mp4", 440, "red"), make_clip(tmp_path / "b.mp4", 880, "blue")

    evidence = tmp_path / "a.evidence.json"
    run(TOOLS["media-annotate"], a, "--output", evidence)
    assert json.loads(evidence.read_text())["probe"]["duration_seconds"] == pytest.approx(2, abs=0.2)

    hits = json.loads(run(TOOLS["omniedit-skills"], "cut on action continuity", "--root", ROOT, "--top-k", "3").stdout)
    assert hits["results"][0]["name"] == "cutting-on-action"

    edl = {"schema_version": "1.0", "project": {"title": "end-to-end"}, "frame_rate": 25,
           "timeline_duration_seconds": 4.0,
           "sources": [{"id": "s1", "uri": str(a), "duration_seconds": 2.0, "media_type": "video"},
                       {"id": "s2", "uri": str(b), "duration_seconds": 2.0, "media_type": "video"}],
           "clips": [{"id": "c1", "source_id": "s1", "source_in_seconds": 0, "source_out_seconds": 2,
                      "timeline_start_seconds": 0, "track": "V1", "media_kind": "video"},
                     {"id": "c2", "source_id": "s2", "source_in_seconds": 0, "source_out_seconds": 2,
                      "timeline_start_seconds": 2, "track": "V1", "media_kind": "video"}]}
    edl_path = tmp_path / "edit.edl.json"
    edl_path.write_text(json.dumps(edl))
    run(TOOLS["omniedit-edl"], edl_path)

    final = tmp_path / "final.mp4"
    run(TOOLS["omniedit-render"], "render", edl_path, "--output", final)
    verification = json.loads(run(TOOLS["omniedit-render"], "verify", final).stdout)
    assert verification

    reports = tmp_path / "evidence"
    run(TOOLS["omniedit-render"], "evidence", final, "--output-dir", reports, "--samples", "4", "--columns", "2")
    assert (reports / "frame-contact-sheet.png").stat().st_size > 0

    # Editorial sanity: the technical checks above would pass even with the clips swapped.
    duration = float(json.loads(run(FFPROBE, "-v", "error", "-show_format", "-of", "json", final).stdout)["format"]["duration"])
    assert duration == pytest.approx(4.0, abs=0.25)
    assert tone_frequency(final, 0.5) == pytest.approx(440, rel=0.05)
    assert tone_frequency(final, 2.5) == pytest.approx(880, rel=0.05)

    perceive = shutil.which("omniedit-perceive")
    if perceive:
        bundle = tmp_path / "bundle"
        run(perceive, final, "-o", bundle, "--every", "1")
        assert (bundle / "perception.json").is_file() and (bundle / "sheets" / "sheet_001.jpg").is_file()
