"""Adapter from shared Timeline JSON to smash-cut input."""
from omniedit_common import adapt_shared_timeline

def adapt_timeline(value):
    result = adapt_shared_timeline(value, start_field="start", end_field="end", duration_field="duration")
    result.setdefault("project", result.get("title", "Untitled"))
    return result
