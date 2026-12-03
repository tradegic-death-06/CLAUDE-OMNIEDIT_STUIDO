"""Metadata-level continuity checks; does not inspect image pixels."""
def continuity_score(asset: dict, segment: dict) -> tuple[float,list[str]]:
    score=1.0; warnings=[]
    if segment.get("location") and asset.get("location") and segment["location"] != asset["location"]:
        score-=0.45; warnings.append("location differs from A-roll metadata")
    if segment.get("time_of_day") and asset.get("time_of_day") and segment["time_of_day"].lower()!=asset["time_of_day"].lower():
        score-=0.25; warnings.append("time-of-day metadata differs")
    if segment.get("screen_direction") and asset.get("screen_direction") and segment["screen_direction"] not in (asset["screen_direction"], "neutral"):
        score-=0.2; warnings.append("screen-direction metadata may conflict")
    if segment.get("continuity_group") and asset.get("continuity_group") and segment["continuity_group"] != asset["continuity_group"]:
        score-=0.2; warnings.append("continuity-group metadata differs")
    return max(0.0,score),warnings
