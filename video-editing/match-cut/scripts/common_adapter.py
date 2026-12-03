"""Compatibility adapter from shared Timeline JSON to match-cut input."""
from omniedit_common import adapt_shared_timeline

def adapt_timeline(value):
    shots=value.get("shots",[]) if isinstance(value,dict) else []
    if not shots or not all(isinstance(item,dict) and ("start" in item or "start_seconds" in item) and ("end" in item or "end_seconds" in item) for item in shots):
        return value
    result=adapt_shared_timeline(value,start_field="start",end_field="end",duration_field="duration",
                                 strict=False)
    for shot in result["shots"]:
        if "time_seconds" not in shot:
            start=shot.get("start",shot.get("start_seconds"))
            if isinstance(start,(int,float)) and not isinstance(start,bool) and start>=0:
                shot["time_seconds"]=start
    return result
