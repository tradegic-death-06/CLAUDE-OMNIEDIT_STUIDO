"""Filesystem project audit. Not an NLE project parser."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .findings import Finding, sort_key
from .scan import MEDIA, now_unix, walk

PROJECT_EXT = {".prproj", ".drp", ".dra", ".fcpxml", ".fcpxmld", ".aep", ".otio", ".edl", ".aaf", ".xml", ".kdenlive", ".veg"}
SUGGESTED = ("footage", "audio", "music", "graphics", "exports", "project-files")
BAD_CHARS = re.compile(r'[<>:"|?*\x00-\x1f]')
WINDOWS_PATH_LIMIT = 260


def audit(root: Path, follow_symlinks: bool = False) -> dict[str, Any]:
    root = Path(root)
    if not root.is_dir():
        raise ValueError(f"Not a project directory: {root}")
    files, skipped = walk(root, True, follow_symlinks)
    rels = {p: p.relative_to(root).as_posix() for p in files}
    media = [p for p in files if p.suffix.lower() in MEDIA]
    projects = [p for p in files if p.suffix.lower() in PROJECT_EXT]
    findings: list[Finding] = []
    empty = [rels[p] for p in files if _size(p) == 0]
    for rel in empty:
        findings.append(Finding("warning", "EMPTY_FILE", rel, "Zero-byte project file.", {"size_bytes": 0}))
    for p in files:
        rel = rels[p]
        if BAD_CHARS.search(p.name) or p.name != p.name.rstrip(" ."):
            findings.append(Finding("warning", "UNSAFE_FILENAME", rel, "Name has characters or trailing space/dot that break relinking on other systems."))
        if len(str(p.resolve())) > WINDOWS_PATH_LIMIT:
            findings.append(Finding("warning", "PATH_TOO_LONG", rel, f"Absolute path exceeds {WINDOWS_PATH_LIMIT} characters (Windows limit).", {"length": len(str(p.resolve()))}))
    exact: dict[str, list[str]] = {}
    folded: dict[str, set[str]] = {}
    for p in media:
        exact.setdefault(p.name, []).append(rels[p])
        folded.setdefault(p.name.casefold(), set()).add(p.name)
    for name, paths in sorted(exact.items()):
        if len(paths) > 1:
            findings.append(Finding("warning", "DUPLICATE_BASENAME", sorted(paths)[0],
                                    "Same file name in several folders; NLEs may relink to the wrong one.", {"paths": sorted(paths)}))
    for key, names in sorted(folded.items()):
        if len(names) > 1:
            paths = sorted(x for n in names for x in exact[n])
            findings.append(Finding("warning", "CASE_COLLISION", paths[0],
                                    "Names differ only by letter case; they collide on case-insensitive systems.", {"paths": paths}))
    if not media:
        findings.append(Finding("info", "NO_MEDIA_FOUND", ".", "No recognised media files."))
    if not projects:
        findings.append(Finding("info", "NO_PROJECT_FILE_FOUND", ".", "No recognised project or interchange file (prproj, drp, fcpxml, aep, otio, edl, aaf, xml...)."))
    existing = {p.name.casefold() for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")}
    missing_dirs = [x for x in SUGGESTED if x not in existing]
    return {"report_type": "project_audit", "schema_version": "2.0", "generated_unix": now_unix(), "root": str(root.resolve()),
            "summary": {"files_total": len(files), "media_files": len(media), "project_files": len(projects),
                        "empty_files": len(empty), "skipped": skipped, "suggested_media_directories_missing": missing_dirs},
            "findings": [f.as_dict() for f in sorted(findings, key=sort_key)],
            "limitations": ["Filesystem audit only; not a native NLE project parser.",
                            "Cannot infer offline-media references inside proprietary project formats.",
                            "Directory suggestions are advisory."]}


def _size(p: Path) -> int:
    try:
        return p.stat().st_size
    except OSError:
        return -1
