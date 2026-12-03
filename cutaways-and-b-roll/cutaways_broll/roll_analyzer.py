"""A-roll metadata analysis and editorial visual-need extraction."""
from .models import EditorialError, as_list, number, require_text

VALID_NEEDS = {"show_process", "show_subject", "establish_context", "illustrate_concept", "cover_edit", "show_detail", "support_mood", "unspecified"}

def analyze_a_roll(segments: list[dict]) -> list[dict]:
    if not isinstance(segments, list): raise EditorialError("a_roll must be a list")
    result=[]; seen=set()
    for i, raw in enumerate(segments):
        if not isinstance(raw, dict): raise EditorialError(f"a_roll[{i}] must be an object")
        s=dict(raw); sid=require_text(s.get("segment_id"), f"a_roll[{i}].segment_id")
        if sid in seen: raise EditorialError(f"duplicate segment_id: {sid}")
        seen.add(sid)
        s["start"]=number(s.get("start"), f"{sid}.start", minimum=0)
        s["end"]=number(s.get("end"), f"{sid}.end", minimum=0)
        if s["end"] <= s["start"]: raise EditorialError(f"{sid}.end must be greater than start")
        s["topic"]=str(s.get("topic", "")).strip().lower()
        s["visual_need"]=str(s.get("visual_need", "")).strip().lower()
        s["subjects"]=[str(x).lower() for x in as_list(s.get("subjects"), f"{sid}.subjects", optional=True)]
        s["location"]=str(s.get("location", "")).strip().lower()
        s["edit_points"]=[number(x, f"{sid}.edit_points", minimum=0) for x in as_list(s.get("edit_points"), f"{sid}.edit_points", optional=True)]
        if any(p < s["start"] or p > s["end"] for p in s["edit_points"]): raise EditorialError(f"{sid}.edit_points must fall within the segment")
        s["need_type"]=str(s.get("need_type", "unspecified")).strip().lower()
        if s["need_type"] not in VALID_NEEDS: raise EditorialError(f"{sid}.need_type is not supported")
        result.append(s)
    return sorted(result, key=lambda x: (x["start"], x["end"], x["segment_id"]))
