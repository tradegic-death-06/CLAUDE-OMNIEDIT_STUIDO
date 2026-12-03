"""Coverage-gap detection and asset-to-segment coverage summaries."""
from .models import overlap

def detect_gaps(segments: list[dict], recommendations: list[dict], threshold: float = 55.0) -> list[dict]:
    by_segment={}
    for r in recommendations: by_segment.setdefault(r["a_roll_segment"], []).append(r)
    gaps=[]
    for s in segments:
        candidates=by_segment.get(s["segment_id"], [])
        if not candidates or max(x["score"] for x in candidates) < threshold:
            gaps.append({"segment_id":s["segment_id"],"topic":s.get("topic",""),"reason":"no sufficiently relevant supporting asset","suggested_shot_need":s.get("visual_need") or s.get("need_type")})
    return gaps

def covered_edit_points(segments: list[dict], recommendations: list[dict]) -> list[dict]:
    result=[]
    for s in segments:
        pts=s.get("edit_points", [])
        result.append({"segment_id":s["segment_id"],"edit_points":pts,"has_cutaway_candidate":any(r["a_roll_segment"]==s["segment_id"] and r["editorial_purpose"]=="cutaway_coverage" for r in recommendations)})
    return result
