"""Adapter from shared Timeline JSON to the J/L-cut input contract."""
from omniedit_common import adapt_shared_timeline


def adapt_timeline(value):
    if not isinstance(value, dict):
        raise ValueError("Project root must be an object.")
    title = value.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string.")
    if value.get("duration", value.get("duration_seconds")) is None:
        raise ValueError("duration_seconds (or shared duration) is required")
    return adapt_shared_timeline(
        value,
        start_field="start_seconds",
        end_field="end_seconds",
        duration_field="duration_seconds",
        strict=True,
    )
