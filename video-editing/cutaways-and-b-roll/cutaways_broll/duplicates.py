"""Duplicate detection from metadata only. It never claims the pixels match."""
from __future__ import annotations

from collections import defaultdict

from .relevance import tokens
from .util import overlap_seconds


def find_duplicates(assets: list[dict]) -> list[dict]:
    found: list[dict] = []
    groups: dict[tuple, list[str]] = defaultdict(list)
    for a in assets:
        key = (a["description"], a["location"], tuple(sorted(a["subjects"])), tuple(sorted(a["actions"])), a["shot_type"])
        groups[key].append(a["asset_id"])
    exact = set()
    for ids in groups.values():
        if len(ids) > 1:
            found.append({"asset_ids": ids, "kind": "identical_metadata",
                          "basis": "identical descriptive metadata (not a visual comparison)"})
            exact.update(ids)
    by_file: dict[str, list[dict]] = defaultdict(list)
    for a in assets:
        if a["source_file"] and a["source_in"] is not None:
            by_file[a["source_file"]].append(a)
    for file, items in by_file.items():
        for i, a in enumerate(items):
            for b in items[i + 1:]:
                if overlap_seconds(a["source_in"], a["source_out"], b["source_in"], b["source_out"]) > 0:
                    found.append({"asset_ids": [a["asset_id"], b["asset_id"]], "kind": "overlapping_source_range",
                                  "basis": f"both draw on {file} with overlapping source ranges"})
    toks = {a["asset_id"]: tokens(a["description"] + " " + " ".join(a["subjects"] + a["actions"])) for a in assets}
    for i, a in enumerate(assets):
        for b in assets[i + 1:]:
            if a["asset_id"] in exact and b["asset_id"] in exact:
                continue
            ta, tb = toks[a["asset_id"]], toks[b["asset_id"]]
            if ta and tb and a["location"] == b["location"] and a["shot_type"] == b["shot_type"] \
                    and len(ta & tb) / len(ta | tb) >= 0.8:
                found.append({"asset_ids": [a["asset_id"], b["asset_id"]], "kind": "similar_metadata",
                              "basis": "very similar descriptive metadata, same place and shot type (not a visual comparison)"})
    return found
