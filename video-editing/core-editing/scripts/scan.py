"""Read-only directory scan: media inventory, ignored files, symlinks and image-sequence gaps."""
from __future__ import annotations

import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from .findings import Finding
from .probe import probe as run_probe

VIDEO = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mpg", ".mpeg", ".mts", ".m2ts", ".mxf"}
AUDIO = {".wav", ".mp3", ".aac", ".m4a", ".flac", ".aiff", ".aif", ".ogg"}
IMAGE = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp", ".exr", ".dpx"}
MEDIA = VIDEO | AUDIO | IMAGE
SYSTEM_NAMES = {".ds_store", "thumbs.db", "desktop.ini"}
SEQ = re.compile(r"^(?P<stem>.*?)(?P<num>\d{3,})(?P<ext>\.[^.]+)$")


def kind(path: Path) -> str:
    ext = path.suffix.lower()
    return "video" if ext in VIDEO else "audio" if ext in AUDIO else "image" if ext in IMAGE else "other"


def is_ignored(path: Path) -> bool:
    n = path.name.lower()
    return n.startswith(".") or n.startswith("._") or n in SYSTEM_NAMES


def walk(root: Path, recursive: bool = True, follow_symlinks: bool = False) -> tuple[list[Path], dict[str, int]]:
    """Return (files, skipped counts). Symlinks are skipped unless asked for; hidden/system files are ignored."""
    files: list[Path] = []
    skipped = {"hidden_or_system": 0, "symlinks": 0}
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            entries = sorted(os.scandir(current), key=lambda e: e.name.casefold())
        except OSError:
            continue
        for e in entries:
            p = Path(e.path)
            if e.is_symlink() and not follow_symlinks:
                skipped["symlinks"] += 1
                continue
            if e.name.startswith(".") or e.name.lower() in SYSTEM_NAMES:
                skipped["hidden_or_system"] += 1
                continue
            if e.is_dir(follow_symlinks=follow_symlinks):
                if recursive:
                    stack.append(p)
            elif e.is_file(follow_symlinks=follow_symlinks):
                files.append(p)
    return files, skipped


def find_sequences(records: list[dict]) -> tuple[list[dict], list[Finding]]:
    """Group numbered images (frame_0001.png ...) and report missing frame numbers."""
    groups: dict[tuple, list[tuple[int, int, str]]] = {}
    for r in records:
        if r["kind"] != "image":
            continue
        pure = Path(r["path"])
        m = SEQ.match(pure.name)
        if m:
            groups.setdefault((str(pure.parent), m["stem"], m["ext"].lower(), len(m["num"])), []).append((int(m["num"]), r["size_bytes"], r["path"]))
    seqs, findings = [], []
    for (folder, stem, ext, pad), items in sorted(groups.items()):
        if len(items) < 3:
            continue
        nums = sorted(n for n, _, _ in items)
        missing = sorted(set(range(nums[0], nums[-1] + 1)) - set(nums))
        pattern = (f"{folder}/" if folder != "." else "") + f"{stem}%0{pad}d{ext}"
        seq = {"pattern": pattern, "first": nums[0], "last": nums[-1], "frames": len(nums), "missing_frames": missing[:50],
               "missing_count": len(missing)}
        seqs.append(seq)
        if missing:
            findings.append(Finding("error", "SEQUENCE_GAP", pattern, f"Image sequence is missing {len(missing)} frame(s).",
                                    {"first": nums[0], "last": nums[-1], "missing_frames": missing[:50], "missing_count": len(missing)}))
        zero = [p for n, size, p in items if size == 0]
        if zero:
            findings.append(Finding("error", "SEQUENCE_EMPTY_FRAME", pattern, "Image sequence contains empty frame files.", {"files": zero[:20]}))
    return seqs, findings


def inventory(root: Path, use_probe: bool = True, recursive: bool = True, executable: str = "ffprobe",
              timeout: float = 30, jobs: int = 4, follow_symlinks: bool = False,
              probe_fn=run_probe) -> dict[str, Any]:
    root = Path(root)
    if not root.is_dir():
        raise ValueError(f"Not a readable directory: {root}")
    if not 1 <= jobs <= 16:
        raise ValueError("jobs must be between 1 and 16")
    paths, skipped = walk(root, recursive, follow_symlinks)
    records: list[dict] = []
    failures: list[dict] = []
    for path in sorted((p for p in paths if p.suffix.lower() in MEDIA), key=lambda p: str(p).casefold()):
        try:
            st = path.stat()
        except OSError as exc:
            failures.append({"path": str(path), "error": str(exc)})
            continue
        records.append({"path": path.relative_to(root).as_posix(), "absolute_path": str(path.resolve()), "kind": kind(path),
                        "extension": path.suffix.lower(), "size_bytes": st.st_size, "modified_unix": int(st.st_mtime)})
    if use_probe:
        todo = [r for r in records if r["kind"] != "image" and r["size_bytes"] > 0]

        def work(rec: dict) -> None:
            try:
                rec["probe"] = probe_fn(Path(rec["absolute_path"]), executable, timeout)
            except RuntimeError as exc:
                rec["probe_error"] = str(exc)
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            list(pool.map(work, todo))
        failures += [{"path": r["path"], "error": r["probe_error"]} for r in records if "probe_error" in r]
    sequences, scan_findings = find_sequences(records)
    totals = {"files": len(records), "bytes": sum(r["size_bytes"] for r in records)}
    totals.update({k: sum(r["kind"] == k for r in records) for k in ("video", "audio", "image")})
    return {"report_type": "media_inventory", "schema_version": "2.0", "root": str(root.resolve()),
            "probed": use_probe, "totals": totals, "skipped": skipped, "image_sequences": sequences,
            "files": records, "probe_failures": failures, "scan_findings": [f.as_dict() for f in scan_findings]}


def now_unix() -> int:
    """Honours SOURCE_DATE_EPOCH so reports can be reproducible."""
    env = os.environ.get("SOURCE_DATE_EPOCH", "")
    return int(env) if env.isdigit() else int(time.time())
