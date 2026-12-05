"""Cached inverted-index BM25 retrieval over catalogued SKILL.md files.

A hashed fingerprint covers catalog metadata and every referenced SKILL.md file's
size and mtime_ns. Persistent and process caches avoid retokenizing unchanged
documents; query scoring visits postings for query terms.
"""
from __future__ import annotations

import json
import math
import os
import re
import hashlib
import heapq
import shutil
import subprocess
from decimal import Decimal, InvalidOperation
from collections import Counter
from pathlib import Path
from typing import Any

TOKEN_RE = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", re.IGNORECASE)
FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.DOTALL)
CACHE_NAME = "retrieval-index-v1.json"
_INDEX_CACHE: dict[tuple[str, str], dict[str, Any]] = {}
_CATALOG_CACHE: dict[str, tuple[tuple[int, int], list[Any]]] = {}


def _tokens(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def _frontmatter(text: str) -> tuple[dict[str, str], str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip().strip(chr(34) + chr(39))
    return fields, match.group(2)


def _safe_skill_path(root: Path, relative: str) -> Path | None:
    """Resolve a catalog/cache path while rejecting traversal and symlink escapes."""
    if not isinstance(relative, str) or not relative.strip():
        return None
    if "\x00" in relative or "\\" in relative:
        return None
    relative_path = Path(relative)
    if relative_path.is_absolute() or ".." in relative_path.parts:
        return None
    base = root.resolve()
    try:
        candidate = (base / relative_path / "SKILL.md").resolve(strict=True)
        candidate.relative_to(base)
    except (OSError, RuntimeError, ValueError):
        return None
    if not candidate.is_file():
        return None
    return candidate


def _bulk_skill_stats(root: Path) -> dict[str, tuple[int, int]] | None:
    """Use GNU find's single native traversal on POSIX to collect many file stats."""
    finder = shutil.which("find")
    if os.name != "posix" or finder is None:
        return None
    try:
        result = subprocess.run(
            [finder, os.fspath(root), "-type", "f", "-name", "SKILL.md",
             "-printf", "%P\\0%s\\0%T@\\0"],
            capture_output=True, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    fields = result.stdout.split(b"\\0")
    stats: dict[str, tuple[int, int]] = {}
    for index in range(0, len(fields) - 2, 3):
        try:
            relative = fields[index].decode("utf-8", errors="strict")
            size = int(fields[index + 1])
            mtime_ns = int(Decimal(fields[index + 2].decode("ascii")) * Decimal(1_000_000_000))
        except (UnicodeError, ValueError, InvalidOperation):
            continue
        stats[relative] = (size, mtime_ns)
    return stats


def _catalog(root: Path) -> tuple[list[Any], str]:
    """Load catalog metadata and fingerprint every referenced SKILL.md stat."""
    path = root / "skill-catalog.json"
    try:
        stat = path.stat()
        catalog_stat = (stat.st_mtime_ns, stat.st_size)
        cached = _CATALOG_CACHE.get(str(root))
        if cached is not None and cached[0] == catalog_stat:
            entries = cached[1]
        else:
            value = json.loads(path.read_text(encoding="utf-8"))
            entries = value.get("skills") if isinstance(value, dict) else None
            if not isinstance(entries, list):
                raise ValueError("skill-catalog.json must contain a skills array")
            _CATALOG_CACHE[str(root)] = (catalog_stat, entries)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read skill catalog at {path}: {exc}") from exc

    digest = hashlib.sha256()
    digest.update(f"catalog:{catalog_stat[0]}:{catalog_stat[1]}\n".encode())
    root_text = os.fspath(root)
    bulk_stats = _bulk_skill_stats(root)
    for entry in entries:
        if not isinstance(entry, dict):
            digest.update(b"invalid-entry\0")
            continue
        relative = entry.get("path")
        if (not isinstance(relative, str) or not relative.strip()
                or "\x00" in relative or "\\" in relative
                or os.path.isabs(relative) or ".." in relative.split("/")):
            digest.update(b"missing-or-unsafe\0")
            continue
        digest.update(relative.encode("utf-8", errors="backslashreplace"))
        digest.update(b"\0")
        try:
            # os.stat avoids repeated pathlib object construction on large catalogs.
            skill_stat = os.stat(os.path.join(root_text, relative, "SKILL.md"))
            digest.update(skill_stat.st_size.to_bytes(8, "big", signed=False))
            digest.update(skill_stat.st_mtime_ns.to_bytes(8, "big", signed=False))
        except OSError:
            digest.update(b"unstatable\0")
    return entries, digest.hexdigest()


def _build_index(root: Path, entries: list[Any], fingerprint: str,
                 max_document_bytes: int) -> dict[str, Any]:
    docs: list[dict[str, Any]] = []
    postings: dict[str, list[list[int]]] = {}
    document_frequency: Counter[str] = Counter()
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        relative = entry.get("path")
        path = _safe_skill_path(root, relative)
        if path is None:
            continue
        try:
            if path.stat().st_size > max_document_bytes:
                continue
            raw = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        fields, body = _frontmatter(raw)
        name = fields.get("name") or str(entry.get("name") or path.parent.name)
        description = fields.get("description", "")
        headings = [line.lstrip("#").strip() for line in body.splitlines()
                    if line.startswith("#") and line.lstrip("#").strip()]
        title_text = " ".join((name, path.parent.name))
        weighted: Counter[str] = Counter()
        for text, weight in ((title_text, 3), (description, 2),
                             (" ".join(headings), 2), (body, 1)):
            weighted.update({term: count * weight for term, count in Counter(_tokens(text)).items()})
        doc_id = len(docs)
        docs.append({"name": name, "path": str(relative), "description": description,
                     "headings": headings, "length": sum(weighted.values())})
        for term, frequency in weighted.items():
            postings.setdefault(term, []).append([doc_id, frequency])
            document_frequency[term] += 1
    average_length = (sum(d["length"] for d in docs) / len(docs)) if docs else 1.0
    k1, b = 1.5, 0.75
    doc_norms = [k1 * (1.0 - b + b * doc["length"] / average_length) for doc in docs]
    return {
        "version": 1, "catalog_fingerprint": fingerprint, "documents": docs,
        "postings": postings, "document_frequency": dict(document_frequency),
        "average_length": average_length, "doc_norms": doc_norms,
    }


def _valid_cached_index(root: Path, entries: list[Any], cached: Any) -> bool:
    """Validate cache shape and re-check every cached document path before use."""
    if not isinstance(cached, dict) or cached.get("version") != 1:
        return False
    docs = cached.get("documents")
    postings = cached.get("postings")
    dfs = cached.get("document_frequency")
    if not isinstance(docs, list) or not isinstance(postings, dict) or not isinstance(dfs, dict):
        return False
    allowed = {
        entry.get("path") for entry in entries
        if isinstance(entry, dict) and _safe_skill_path(root, entry.get("path")) is not None
    }
    for doc in docs:
        if not isinstance(doc, dict):
            return False
        relative = doc.get("path")
        if (not isinstance(relative, str) or relative not in allowed
                or _safe_skill_path(root, relative) is None):
            return False
    for term, rows in postings.items():
        if not isinstance(term, str) or not isinstance(rows, list):
            return False
        for row in rows:
            if (not isinstance(row, list) or len(row) != 2
                    or isinstance(row[0], bool) or not isinstance(row[0], int)
                    or row[0] < 0 or row[0] >= len(docs)
                    or isinstance(row[1], bool) or not isinstance(row[1], int) or row[1] < 1):
                return False
    if any(not isinstance(term, str) or isinstance(count, bool)
           or not isinstance(count, int) or count < 0 or count > len(docs)
           for term, count in dfs.items()):
        return False
    average = cached.get("average_length")
    norms = cached.get("doc_norms")
    if not (isinstance(average, (int, float)) and not isinstance(average, bool)
            and math.isfinite(average) and average > 0):
        return False
    return (isinstance(norms, list) and len(norms) == len(docs)
            and all(isinstance(value, (int, float)) and not isinstance(value, bool)
                    and math.isfinite(value) and value > 0 for value in norms))


def _load_index(root: Path, entries: list[Any], fingerprint: str,
                max_document_bytes: int, *, rebuild: bool = False) -> dict[str, Any]:
    key = (str(root), fingerprint)
    if not rebuild and key in _INDEX_CACHE:
        # This object was built or disk-validated in this process. Per-file
        # stat fingerprints below invalidate it when any referenced skill changes.
        return _INDEX_CACHE[key]
    cache_path = root / ".omniedit-cache" / CACHE_NAME
    index = None
    if not rebuild:
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if (isinstance(cached, dict)
                    and cached.get("catalog_fingerprint") == fingerprint
                    and _valid_cached_index(root, entries, cached)):
                index = cached
        except (OSError, UnicodeError, json.JSONDecodeError, AttributeError, TypeError):
            pass
    if index is None:
        index = _build_index(root, entries, fingerprint, max_document_bytes)
        try:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = cache_path.with_suffix(cache_path.suffix + ".tmp")
            temporary.write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            os.replace(temporary, cache_path)
        except OSError:
            # Cache persistence is optional: read-only or unavailable storage must
            # never prevent a fresh in-memory index from being used.
            pass
    # Keep at most one in-process index per repository root. Repeated edits must
    # not accumulate stale 20k-document indexes in long-running processes.
    for old_key in tuple(_INDEX_CACHE):
        if old_key[0] == str(root) and old_key != key:
            _INDEX_CACHE.pop(old_key, None)
    _INDEX_CACHE[key] = index
    return index


def clear_index_cache() -> None:
    """Clear the process-local index cache (primarily useful for tests)."""
    _INDEX_CACHE.clear()
    _CATALOG_CACHE.clear()


def search_skills(query: str, *, root: str | Path = ".", top_k: int = 5,
                  max_document_bytes: int = 1_000_000,
                  rebuild_index: bool = False) -> list[dict[str, Any]]:
    """Return BM25-ranked matches using a persistent inverted-index cache.

    The fingerprint includes size and mtime_ns for every catalogued SKILL.md, so
    editing a skill invalidates the persistent and process-local index even when the
    catalog itself is unchanged. Cache writes are optional and read-only-safe.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be non-empty text")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be a positive integer")
    if isinstance(max_document_bytes, bool) or not isinstance(max_document_bytes, int) or max_document_bytes < 1:
        raise ValueError("max_document_bytes must be a positive integer")
    root_path = Path(root).resolve()
    entries, fingerprint = _catalog(root_path)
    terms = list(dict.fromkeys(_tokens(query)))
    if not terms:
        return []
    index = _load_index(root_path, entries, fingerprint, max_document_bytes, rebuild=rebuild_index)
    docs = index["documents"]
    if not docs:
        return []
    postings = index["postings"]
    dfs = index["document_frequency"]
    n_docs = len(docs)
    doc_norms = index["doc_norms"]
    k1 = 1.5
    scores = [0.0] * n_docs
    matched_terms: list[list[str]] = [[] for _ in range(n_docs)]
    for term in terms:
        rows = postings.get(term, [])
        if not rows:
            continue
        inverse = math.log(1.0 + (n_docs - dfs[term] + 0.5) / (dfs[term] + 0.5))
        for doc_id, frequency in rows:
            contribution = inverse * (frequency * (k1 + 1.0) / (frequency + doc_norms[doc_id]))
            scores[doc_id] += contribution
            matched_terms[doc_id].append(term)
    candidates = (doc_id for doc_id, score in enumerate(scores) if score > 0.0)
    top_ids = heapq.nsmallest(
        top_k, candidates,
        key=lambda doc_id: (-scores[doc_id], docs[doc_id]["name"], docs[doc_id]["path"]),
    )
    return [
        {"name": docs[doc_id]["name"], "path": docs[doc_id]["path"],
         "description": docs[doc_id]["description"], "score": round(scores[doc_id], 6),
         "matched_terms": matched_terms[doc_id], "sections": docs[doc_id]["headings"][:12]}
        for doc_id in top_ids
    ]
