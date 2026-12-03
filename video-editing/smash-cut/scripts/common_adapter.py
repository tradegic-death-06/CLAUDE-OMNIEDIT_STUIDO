"""Adapter from shared Timeline JSON to smash-cut input."""
from .errors import InputError
from omniedit_common import adapt_shared_timeline

def adapt_timeline(value):
    try:
        if not isinstance(value,dict):
            raise ValueError("input must be a JSON object")
        result=adapt_shared_timeline(value,start_field="start",end_field="end",
                                     duration_field="duration",strict=True)
        result.setdefault("project",value.get("project",value.get("title","Untitled")))
        return result
    except ValueError as exc:
        raise InputError(str(exc)) from exc
