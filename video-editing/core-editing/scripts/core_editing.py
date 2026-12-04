"""Read-only media inventory, technical validation, project audit and reporting.

Python 3.10+. FFprobe is required for stream inspection and optional for a
filename/size inventory. Source media and project files are never modified.
"""
from __future__ import annotations
import argparse
import json
import shutil
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from omniedit_common.reporting import render_json

VIDEO = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mpg", ".mpeg", ".mts", ".m2ts", ".mxf"}
AUDIO = {".wav", ".mp3", ".aac", ".m4a", ".flac", ".aiff", ".aif", ".ogg"}
IMAGE = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp", ".exr"}
MEDIA = VIDEO | AUDIO | IMAGE

@dataclass
class Finding:
    severity: str
    code: str
    path: str
    message: str
    evidence: dict[str, Any]

def kind(path: Path) -> str:
    ext = path.suffix.lower()
    return "video" if ext in VIDEO else "audio" if ext in AUDIO else "image" if ext in IMAGE else "other"

def probe(path: Path, executable: str = "ffprobe", timeout: float = 30) -> dict[str, Any]:
    binary = shutil.which(executable)
    if not binary:
        raise RuntimeError(f"{executable} not found. Install FFmpeg/FFprobe or use inventory --no-probe.")
    cmd = [binary, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"FFprobe timed out after {timeout:g}s") from exc
    except OSError as exc:
        raise RuntimeError(f"Could not start FFprobe: {exc}") from exc
    if result.returncode:
        raise RuntimeError(f"FFprobe exit {result.returncode}: {result.stderr.strip()[-1500:]}")
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"FFprobe returned invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise RuntimeError("FFprobe JSON root must be an object")
    return data

def inventory(root: Path, use_probe: bool = True, recursive: bool = True,
              executable: str = "ffprobe", timeout: float = 30) -> dict[str, Any]:
    if not root.is_dir():
        raise ValueError(f"Not a readable directory: {root}")
    paths = root.rglob("*") if recursive else root.glob("*")
    records, failures = [], []
    for path in sorted((p for p in paths if p.is_file() and p.suffix.lower() in MEDIA),
                       key=lambda p: str(p).casefold()):
        try:
            stat = path.stat()
            item = {"path": path.relative_to(root).as_posix(), "absolute_path": str(path.resolve()),
                    "kind": kind(path), "extension": path.suffix.lower(),
                    "size_bytes": stat.st_size, "modified_unix": int(stat.st_mtime)}
            if use_probe and item["kind"] != "image":
                try:
                    item["probe"] = probe(path, executable, timeout)
                except RuntimeError as exc:
                    item["probe_error"] = str(exc)
                    failures.append({"path": item["path"], "error": str(exc)})
            records.append(item)
        except OSError as exc:
            failures.append({"path": str(path), "error": str(exc)})
    totals = {"files": len(records), "bytes": sum(x["size_bytes"] for x in records)}
    totals.update({k: sum(x["kind"] == k for x in records) for k in ("video", "audio", "image", "other")})
    return {"report_type": "media_inventory", "schema_version": "1.0",
            "generated_unix": int(time.time()), "root": str(root.resolve()),
            "totals": totals, "files": records, "probe_failures": failures}

def validate(data: dict[str, Any], profile: dict[str, Any] | None = None) -> list[Finding]:
    profile = profile or {}
    findings = []
    for item in data.get("files", []):
        path = item.get("path", "")
        if item.get("probe_error"):
            findings.append(Finding("error", "PROBE_FAILED", path, "Could not read media metadata.", {"error": item["probe_error"]})); continue
        if item["kind"] == "image":
            if item["size_bytes"] == 0:
                findings.append(Finding("error", "EMPTY_FILE", path, "Image file is empty.", {}))
            continue
        meta = item.get("probe")
        if not isinstance(meta, dict):
            findings.append(Finding("warning", "PROBE_MISSING", path, "No technical probe data.", {})); continue
        streams, fmt = meta.get("streams", []), meta.get("format", {})
        if not streams:
            findings.append(Finding("error", "NO_STREAMS", path, "No media streams detected.", {})); continue
        try:
            duration = float(fmt.get("duration"))
            if duration <= 0:
                findings.append(Finding("error", "INVALID_DURATION", path, "Duration is not positive.", {"duration": duration}))
            elif duration < float(profile.get("minimum_duration_seconds", 0)):
                findings.append(Finding("warning", "SHORT_DURATION", path, "Below configured minimum duration.", {"duration": duration}))
            maximum = profile.get("maximum_duration_seconds")
            if maximum is not None and duration > float(maximum):
                findings.append(Finding("warning", "LONG_DURATION", path, "Above configured maximum duration.", {"duration": duration}))
        except (TypeError, ValueError):
            pass
        videos = [s for s in streams if s.get("codec_type") == "video"]
        audios = [s for s in streams if s.get("codec_type") == "audio"]
        if item["kind"] == "video" and not videos:
            findings.append(Finding("error", "VIDEO_STREAM_MISSING", path, "Video extension but no video stream.", {}))
        if item["kind"] == "audio" and not audios:
            findings.append(Finding("error", "AUDIO_STREAM_MISSING", path, "Audio extension but no audio stream.", {}))
        if videos:
            stream = videos[0]
            for field, code in (("width", "WIDTH_MISMATCH"), ("height", "HEIGHT_MISMATCH")):
                expected = profile.get("expected_" + field)
                actual = stream.get(field)
                if expected is not None and actual is not None and int(actual) != int(expected):
                    findings.append(Finding("warning", code, path, f"{field} differs from configured target.", {"actual": actual, "expected": expected}))
            expected = profile.get("expected_frame_rate")
            if expected is not None:
                try:
                    a, b = str(stream.get("avg_frame_rate")).split("/", 1)
                    fps = float(a) / float(b)
                    if abs(fps - float(expected)) > float(profile.get("frame_rate_tolerance", .05)):
                        findings.append(Finding("warning", "FRAME_RATE_MISMATCH", path, "Frame rate differs from target.", {"actual": fps, "expected": expected}))
                except (ValueError, ZeroDivisionError):
                    findings.append(Finding("info", "FRAME_RATE_UNAVAILABLE", path, "Average frame rate could not be parsed.", {}))
    return findings

def audit(root: Path) -> dict[str, Any]:
    if not root.is_dir():
        raise ValueError(f"Not a project directory: {root}")
    files = [p for p in root.rglob("*") if p.is_file()]
    media = [p for p in files if p.suffix.lower() in MEDIA]
    empty = [{"path": p.relative_to(root).as_posix(), "size_bytes": 0} for p in files if p.stat().st_size == 0]
    suggested = ("footage", "audio", "music", "graphics", "exports", "project-files")
    existing = {p.name.casefold() for p in root.iterdir() if p.is_dir()}
    findings = [asdict(Finding("warning", "EMPTY_FILE", x["path"], "Zero-byte project file.", x)) for x in empty]
    if not media:
        findings.append(asdict(Finding("info", "NO_MEDIA_FOUND", ".", "No recognised media files.", {})))
    return {"report_type": "project_audit", "schema_version": "1.0", "generated_unix": int(time.time()),
            "root": str(root.resolve()), "summary": {"files_total": len(files), "media_files": len(media),
            "empty_files": len(empty), "suggested_media_directories_missing": [x for x in suggested if x not in existing]},
            "findings": findings, "limitations": ["Filesystem audit only; not a native NLE project parser.",
            "Cannot infer offline-media references inside proprietary project formats.", "Directory suggestions are advisory."]}

def make_report(data=None, findings=None, project_audit=None) -> dict[str, Any]:
    findings = findings or []
    return {"report_type": "core_editing_report", "schema_version": "1.0", "generated_unix": int(time.time()),
            "inventory": data, "project_audit": project_audit, "findings": [asdict(x) for x in findings],
            "summary": {"errors": sum(x.severity == "error" for x in findings),
                        "warnings": sum(x.severity == "warning" for x in findings),
                        "info": sum(x.severity == "info" for x in findings)},
            "interpretation_boundary": "Metadata and folder checks cannot judge story, performance, emotion, continuity meaning or editorial intent."}

def write_json(data: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_json(data), encoding="utf-8")

def write_markdown(data: dict[str, Any], path: Path) -> None:
    s = data.get("summary", {})
    lines = ["# Core Editing Technical Report", "", f"- Errors: {s.get('errors', 0)}", f"- Warnings: {s.get('warnings', 0)}", "", "## Findings", ""]
    for f in data.get("findings", []):
        lines += [f"### [{f['severity'].upper()}] {f['code']}", f"- Path: `{f['path']}`", f"- {f['message']}", f"- Evidence: `{json.dumps(f.get('evidence', {}), ensure_ascii=False)}`", ""]
    if not data.get("findings"):
        lines.append("No findings recorded.")
    lines += ["## Interpretation boundary", "", data.get("interpretation_boundary", "")]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

def load_profile(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot load profile {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("Profile root must be a JSON object.")
    return data

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Read-only media inventory, validation, audit and reports.")
    sub = parser.add_subparsers(dest="op", required=True)
    for name in ("inventory", "validate", "audit", "report"):
        p = sub.add_parser(name)
        p.add_argument("input", type=Path)
        if name != "audit":
            p.add_argument("--profile", type=Path)
            p.add_argument("--ffprobe", default="ffprobe")
            p.add_argument("--timeout", type=float, default=30)
        if name == "inventory":
            p.add_argument("--no-probe", action="store_true")
            p.add_argument("--top-level-only", action="store_true")
        if name == "report":
            p.add_argument("--output-dir", type=Path, default=Path("core-editing-report"))
        else:
            p.add_argument("--output", type=Path, default=Path(f"{name}.json"))
    args = parser.parse_args(argv)
    try:
        if args.op == "audit":
            result = audit(args.input); write_json(result, args.output)
        elif args.op == "inventory":
            result = inventory(args.input, not args.no_probe, not args.top_level_only, args.ffprobe, args.timeout)
            write_json(result, args.output)
        else:
            data = inventory(args.input, True, True, args.ffprobe, args.timeout)
            findings = validate(data, load_profile(args.profile))
            if args.op == "validate":
                result = make_report(data, findings); write_json(result, args.output)
            else:
                result = make_report(data, findings, audit(args.input))
                write_json(result, args.output_dir / "report.json"); write_markdown(result, args.output_dir / "report.md")
        print(json.dumps({"operation": args.op, "completed": True}))
        return 0
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr); return 2

if __name__ == "__main__":
    raise SystemExit(main())