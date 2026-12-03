"""Asset catalog validation, indexing, and duplicate detection."""
from __future__ import annotations
from collections import defaultdict
from .models import EditorialError, as_list, number, require_text

SUPPORTED_PURPOSES = {"explanatory", "contextual", "action_coverage", "detail_insert", "cutaway_coverage", "emotional_atmospheric"}

def validate_assets(assets: list[dict]) -> list[dict]:
    if not isinstance(assets, list):
        raise EditorialError("b_roll must be a list")
    seen = set(); normalized = []
    for i, raw in enumerate(assets):
        if not isinstance(raw, dict): raise EditorialError(f"b_roll[{i}] must be an object")
        a = dict(raw); aid = require_text(a.get("asset_id"), f"b_roll[{i}].asset_id")
        if aid in seen: raise EditorialError(f"duplicate asset_id: {aid}")
        seen.add(aid)
        a["description"] = require_text(a.get("description"), f"{aid}.description")
        a["duration"] = number(a.get("duration"), f"{aid}.duration", minimum=0.001)
        for key in ("subjects", "actions", "purpose", "topics", "tags"):
            values = as_list(a.get(key), f"{aid}.{key}", optional=True)
            if any(not isinstance(v, str) or not v.strip() for v in values):
                raise EditorialError(f"{aid}.{key} entries must be non-empty strings")
            a[key] = [v.strip().lower() for v in values]
        unknown = set(a["purpose"]) - SUPPORTED_PURPOSES
        if unknown: raise EditorialError(f"{aid}.purpose contains unsupported values: {', '.join(sorted(unknown))}")
        a["location"] = str(a.get("location", "")).strip().lower()
        a["shot_type"] = str(a.get("shot_type", "")).strip().lower()
        a["verified_context"] = bool(a.get("verified_context", False))
        a["technical_quality"] = float(a.get("technical_quality", 0.7))
        if not 0 <= a["technical_quality"] <= 1: raise EditorialError(f"{aid}.technical_quality must be between 0 and 1")
        normalized.append(a)
    return normalized

def index_assets(assets: list[dict]) -> dict[str, dict]:
    return {a["asset_id"]: a for a in assets}

def find_duplicates(assets: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for a in assets:
        # Fingerprint is deliberately metadata-based, not a claim of visual identity.
        fingerprint = (a.get("description", "").lower().strip(), a.get("location", ""), tuple(sorted(a.get("subjects", []))), tuple(sorted(a.get("actions", []))))
        if fingerprint != ("", "", (), ()): groups[fingerprint].append(a["asset_id"])
    return [{"asset_ids": ids, "basis": "identical descriptive metadata fingerprint"} for ids in groups.values() if len(ids) > 1]
