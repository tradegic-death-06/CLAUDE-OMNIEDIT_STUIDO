"""Compatibility adapter from shared Timeline JSON to pacing-analysis input."""
from omniedit_common import adapt_shared_timeline


def adapt_timeline(value):
    # Pacing historically accepts numeric shot IDs and sorts shots itself.
    # Keep common mapping, but leave its legacy validation to the skill engine.
    return adapt_shared_timeline(
        value,
        start_field="start_seconds",
        end_field="end_seconds",
        duration_field="duration_seconds",
        strict=False,
    )
