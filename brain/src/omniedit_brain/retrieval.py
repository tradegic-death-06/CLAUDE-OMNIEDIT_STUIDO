"""Bounded BM25 retrieval over catalogued SKILL.md files.

Only the ranked metadata and section headings need to be passed to a reasoning
model; this module never concatenates the entire skill library into a prompt.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

TOKEN_RE = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", re.IGNORECASE)
FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.DOTALL)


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
        fields[key.strip()] = value.strip().strip("\"'")
    return fields, match.group(2)


def _safe_skill_path(root: Path, relative: str) -> Path | None:
    if not isinstance(relative, str) or not relative.strip():
        return None
    base = root.resolve()
    candidate = (base / relative / "SKILL.md").resolve()
    if not candidate.is_relative_to(base) or not candidate.is_file():
        return None
    return candidate


def search_skills(query: str, *, root: str | Path = ".", top_k: int = 5,
                  max_document_bytes: int = 1_000_000) -> list[dict[str, Any]]:
    """Return the top matching catalogued skills using BM25 lexical ranking.

    Retrieval is a shortlist mechanism, not a creative decision or semantic
    embedding model. Results include only compact metadata and relevant headings.
    """
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query must be non-empty text")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be a positive integer")
    if isinstance(max_document_bytes, bool) or not isinstance(max_document_bytes, int) or max_document_bytes < 1:
        raise ValueError("max_document_bytes must be a positive integer")

    root_path = Path(root).resolve()
    catalog_path = root_path / "skill-catalog.json"
    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read skill catalog at {catalog_path}: {exc}") from exc
    entries = catalog.get("skills") if isinstance(catalog, dict) else None
    if not isinstance(entries, list):
        raise ValueError("skill-catalog.json must contain a skills array")

    query_terms = _tokens(query)
    if not query_terms:
        return []

    documents: list[dict[str, Any]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        path = entry.get("path")
        file_path = _safe_skill_path(root_path, path)
        if file_path is None:
            continue
        try:
            if file_path.stat().st_size > max_document_bytes:
                continue
            raw = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        fields, body = _frontmatter(raw)
        name = fields.get("name") or str(entry.get("name") or file_path.parent.name)
        description = fields.get("description", "")
        headings = [line.lstrip("#").strip() for line in body.splitlines()
                    if line.startswith("#") and line.lstrip("#").strip()]
        title_text = " ".join([name, file_path.parent.name])
        heading_text = " ".join(headings)
        weighted_terms: Counter[str] = Counter()
        for field_text, weight in ((title_text, 3), (description, 2), (heading_text, 2), (body, 1)):
            for token in _tokens(field_text):
                weighted_terms[token] += weight
        documents.append({
            "name": name,
            "path": str(entry.get("path")),
            "description": description,
            "headings": headings,
            "terms": weighted_terms,
            "length": sum(weighted_terms.values()),
        })

    if not documents:
        return []
    average_length = sum(item["length"] for item in documents) / len(documents) or 1.0
    document_frequency = Counter()
    for document in documents:
        document_frequency.update(set(document["terms"]))

    scored = []
    k1, b = 1.5, 0.75
    unique_query_terms = list(dict.fromkeys(query_terms))
    for document in documents:
        score = 0.0
        matched = []
        for term in unique_query_terms:
            frequency = document["terms"].get(term, 0)
            if not frequency:
                continue
            matched.append(term)
            df = document_frequency[term]
            inverse = math.log(1.0 + (len(documents) - df + 0.5) / (df + 0.5))
            denominator = frequency + k1 * (1.0 - b + b * document["length"] / average_length)
            score += inverse * (frequency * (k1 + 1.0) / denominator)
        if score > 0:
            scored.append({
                "name": document["name"],
                "path": document["path"],
                "description": document["description"],
                "score": round(score, 6),
                "matched_terms": matched,
                "sections": document["headings"][:12],
            })
    scored.sort(key=lambda item: (-item["score"], item["name"], item["path"]))
    return scored[:top_k]
