"""Cutaway-specific candidate selection and placement windows."""
def is_cutaway(asset: dict) -> bool:
    return "cutaway_coverage" in asset.get("purpose", []) or asset.get("asset_role") == "cutaway"

def placement(segment: dict, asset: dict, minimum: float = 1.5, maximum: float = 5.0) -> tuple[float,float]:
    start, end = segment["start"], segment["end"]
    available=max(0.001,end-start)
    duration=min(maximum, asset["duration"], available, max(minimum, available*0.35))
    points=segment.get("edit_points", [])
    anchor=points[0] if points else start + available*0.5
    pstart=max(start, min(end-duration, anchor-duration*0.35))
    return round(pstart,3), round(pstart+duration,3)
