"""Cached inverted-index BM25 retrieval over catalogued SKILL.md files.

The catalog is the invalidation boundary: update skill-catalog.json whenever skill
metadata or skill content changes. A disk cache and process cache avoid rescanning
and retokenizing the skill library on each query. Query scoring visits postings for
the query terms, not every skill document.
"""
from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from pathlib import Path
from typing import Any

TOKEN_RE = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", re.IGNORECASE)
FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.DOTALL)
CACHE_NAME = "retrieval-index-v1.json"
_INDEX_CACHE: dict[tuple[str, int, int], dict[str, Any]] = {}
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
    if not isinstance(relative, str) or not relative.strip():
        return None
    base = root.resolve()
    candidate = (base / relative / "SKILL.md").resolve()
    if not candidate.is_relative_to(base) or not candidate.is_file():
        return None
    return candidate


def _catalog(root: Path) -> tuple[list[Any], tuple[int, int]]:
    path = root / "skill-catalog.json"
    try:
        stat = path.stat()
        fingerprint = (stat.st_mtime_ns, stat.st_size)
        cached = _CATALOG_CACHE.get(str(root))
        if cached is not None and cached[0] == fingerprint:
            return cached[1], fingerprint
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read skill catalog at {path}: {exc}") from exc
    entries = value.get("skills") if isinstance(value, dict) else None
    if not isinstance(entries, list):
        raise ValueError("skill-catalog.json must contain a skills array")
    _CATALOG_CACHE[str(root)] = (fingerprint, entries)
    return entries, fingerprint


def _build_index(root: Path, entries: list[Any], fingerprint: tuple[int, int],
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
    return {
        "version": 1, "catalog_fingerprint": list(fingerprint), "documents": docs,
        "postings": postings, "document_frequency": dict(document_frequency),
        "average_length": (sum(d["length"] for d in docs) / len(docs)) if docs else 1.0,
    }


def _load_index(root: Path, entries: list[Any], fingerprint: tuple[int, int],
                max_document_bytes: int, *, rebuild: bool = False) -> dict[str, Any]:
    key = (str(root), fingerprint[0], fingerprint[1])
    if not rebuild and key in _INDEX_CACHE:
        return _INDEX_CACHE[key]
    cache_path = root / ".omniedit-cache" / CACHE_NAME
    index = None
    if not rebuild:
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if cached.get("version") == 1 and cached.get("catalog_fingerprint") == list(fingerprint):
                index = cached
        except (OSError, UnicodeError, json.JSONDecodeError, AttributeError):
            pass
    if index is None:
        index = _build_index(root, entries, fingerprint, max_document_bytes)
        try:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            temporary = cache_path.with_suffix(cache_path.suffix + ".tmp")
            temporary.write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            os.replace(temporary, cache_path)
        except OSError:
            # Retrieval remains functional when the cache directory is read-only.
            pass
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

    Warm-query work is proportional to postings for query terms rather than to the
    full catalog size. The cache is invalidated by catalog mtime/size; maintainers
    must update the catalog when a skill's searchable content changes.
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
    avg_len = index["average_length"] or 1.0
    k1, b = 1.5, 0.75
    scores: dict[int, tuple[float, list[str]]] = {}
    for term in terms:
        rows = postings.get(term, [])
        if not rows:
            continue
        inverse = math.log(1.0 + (n_docs - dfs[term] + 0.5) / (dfs[term] + 0.5))
        for doc_id, frequency in rows:
            length = docs[doc_id]["length"]
            denominator = frequency + k1 * (1.0 - b + b * length / avg_len)
            contribution = inverse * (frequency * (k1 + 1.0) / denominator)
            score, matched = scores.get(doc_id, (0.0, []))
            matched.append(term)
            scores[doc_id] = (score + contribution, matched)
    ranked = []
    for doc_id, (score, matched) in scores.items():
        doc = docs[doc_id]
        ranked.append({"name": doc["name"], "path": doc["path"],
                       "description": doc["description"], "score": round(score, 6),
                       "matched_terms": matched, "sections": doc["headings"][:12]})
    ranked.sort(key=lambda item: (-item["score"], item["name"], item["path"]))
    return ranked[:top_k]
