"""Lexical relevance between an A-roll segment's need and a B-roll asset's metadata.

This compares words, not pictures. A light suffix stemmer plus optional project
synonyms reduce false misses ("harvesting" vs "harvest"); it is not semantic search.
"""
from __future__ import annotations

import re

STOP = frozenset("the and for with from that this into show about during their they them are was were has have its "
                 "a an of in on to at by is it as or be how why what who".split())


def stem(word: str) -> str:
    if word.endswith("ss"):
        return word
    for suffix, minimum in (("ing", 4), ("ies", 3), ("ed", 4), ("es", 4), ("ly", 4), ("s", 4)):
        if word.endswith(suffix) and len(word) - len(suffix) >= minimum - (1 if suffix == "ies" else 0):
            base = word[: -len(suffix)]
            if suffix == "ies":
                return base + "y"
            if suffix == "ing" and len(base) > 2 and base[-1] == base[-2] and base[-1] not in "ls":
                base = base[:-1]
            return base
    return word


def tokens(value: str, synonyms: list[set[str]] | None = None) -> set[str]:
    out = set()
    canon = {}
    for group in synonyms or []:
        stems = sorted({stem(w) for w in group})
        for w in stems:
            canon[w] = stems[0]
    for raw in re.findall(r"[a-z0-9]+", (value or "").lower()):
        if len(raw) < 3 or raw in STOP:
            continue
        s = stem(raw)
        out.add(canon.get(s, s))
    return out


def asset_terms(asset: dict, synonyms: list[set[str]] | None = None) -> set[str]:
    parts = [asset["description"], *asset["topics"], *asset["tags"], *asset["actions"], *asset["subjects"]]
    return tokens(" ".join(parts), synonyms)


def relevance(segment: dict, asset: dict, synonyms: list[set[str]] | None = None) -> tuple[float | None, dict]:
    """Return (score or None when the segment states no need, detail)."""
    a_terms = asset_terms(asset, synonyms)
    detail: dict = {}
    parts: list[tuple[float, float]] = []
    t_terms = tokens(segment["topic"], synonyms)
    if t_terms:
        cov = len(t_terms & a_terms) / len(t_terms)
        detail["topic_coverage"] = round(cov, 3)
        parts.append((0.5, cov))
    n_terms = tokens(segment["visual_need"], synonyms)
    if n_terms:
        cov = len(n_terms & a_terms) / len(n_terms)
        detail["need_coverage"] = round(cov, 3)
        parts.append((0.2, cov))
    if segment["subjects"]:
        found = sum(1 for s in segment["subjects"] if tokens(s, synonyms) and tokens(s, synonyms) <= a_terms)
        cov = found / len(segment["subjects"])
        detail["subject_coverage"] = round(cov, 3)
        parts.append((0.3, cov))
    if not parts:
        return None, detail
    total = sum(w for w, _ in parts)
    score = sum(w * v for w, v in parts) / total
    if segment["topic"] and segment["topic"] in set(asset["topics"]):
        detail["exact_topic_match"] = True
        score = max(score, 0.9)
    return round(min(1.0, score), 4), detail
