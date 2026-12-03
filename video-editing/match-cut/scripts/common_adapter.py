"""Adapter from shared Timeline JSON to match-cut input."""
from omniedit_common import adapt_shared_timeline

def adapt_timeline(value):
    shots = value.get("shots", []) if isinstance(value, dict) else []
    if not shots or not all(isinstance(item, dict) and ("start" in item or "start_seconds" in item) and ("end" in item or "end_seconds" in item) for item in shots):
        return value
    return adapt_shared_timeline(value, start_field="start", end_field="end", duration_field="duration", time_field="time_seconds")
