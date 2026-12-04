"""Compile an explicit, human/model-authored editorial plan into EDL 1.0.

This is a deterministic contract adapter, not an autonomous editor. It never
selects footage or invents timings: every source range and timeline position
must be supplied by the caller and is preserved in the resulting EDL.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from .edl import validate_edl


class EditorialPlanError(ValueError):
    """Raised when an editorial plan cannot be compiled into a valid EDL."""


def compile_plan(plan: Any) -> dict[str, Any]:
    """Compile a structured approved plan to EDL 1.0 or raise EditorialPlanError.

    Required plan keys: project, sources, clips. Optional keys: frame_rate,
    timeline_duration_seconds, decisions, assumptions, unresolved_questions,
    provenance. Clip records use the EDL 1.0 clip contract unchanged.
    """
    if not isinstance(plan, dict):
        raise EditorialPlanError("plan must be a JSON object")
    required = ("project", "sources", "clips")
    missing = [key for key in required if key not in plan]
    if missing:
        raise EditorialPlanError("missing required plan fields: " + ", ".join(missing))

    # Copy only declared top-level EDL fields. This avoids silently turning
    # arbitrary plan metadata into execution instructions.
    allowed = (
        "project", "frame_rate", "timeline_duration_seconds", "sources",
        "clips", "decisions", "assumptions", "unresolved_questions", "provenance",
    )
    edl: dict[str, Any] = {"schema_version": "1.0"}
    for key in allowed:
        if key in plan:
            edl[key] = deepcopy(plan[key])

    issues = validate_edl(edl)
    if issues:
        details = "; ".join(f"{item['code']} at {item['path']}: {item['message']}" for item in issues)
        raise EditorialPlanError("plan does not satisfy EDL 1.0: " + details)
    return edl
