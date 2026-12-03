"""Adapter from shared Timeline JSON to the J/L-cut input contract."""
from omniedit_common import adapt_shared_timeline

def adapt_timeline(value):
    shots = value.get("shots", []) if isinstance(value, dict) else []
    starts = [x.get("start", x.get("start_seconds")) for x in shots if isinstance(x, dict)]
    if len(starts) == len(shots) and any(starts[i] < starts[i-1] for i in range(1, len(starts))):
        raise ValueError("shots must be supplied in chronological order")
    return adapt_shared_timeline(value, start_field="start_seconds", end_field="end_seconds", duration_field="duration_seconds")
