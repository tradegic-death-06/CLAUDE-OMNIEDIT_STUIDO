"""Purpose matching and B-roll editorial classification."""
PURPOSE_BY_NEED={"show_process":"action_coverage","show_subject":"explanatory","establish_context":"contextual","illustrate_concept":"explanatory","cover_edit":"cutaway_coverage","show_detail":"detail_insert","support_mood":"emotional_atmospheric","unspecified":""}
def intended_purpose(segment: dict, asset: dict) -> str:
    need=segment.get("need_type", "unspecified")
    wanted=PURPOSE_BY_NEED.get(need, "")
    purposes=asset.get("purpose", [])
    if wanted and wanted in purposes: return wanted
    if need == "cover_edit": return "cutaway_coverage"
    return purposes[0] if purposes else "general_support"

def purpose_match(segment: dict, asset: dict) -> float:
    wanted=PURPOSE_BY_NEED.get(segment.get("need_type", "unspecified"), "")
    if not wanted: return 0.7
    return 1.0 if wanted in asset.get("purpose", []) else 0.35
