"""Shot-hold recommendations based on supplied editorial intent and source duration."""
TARGETS={"fast_paced":(1.0,3.0),"interview":(2.0,5.0),"documentary":(2.5,6.0),"cinematic":(3.0,7.0),"commercial":(1.5,4.0),"default":(2.0,5.0)}
def recommended_duration(asset: dict, profile: str, segment: dict) -> float:
    low,high=TARGETS.get(profile,TARGETS["default"])
    if segment.get("need_type")=="establish_context": low+=0.75; high+=1.0
    if segment.get("need_type")=="cover_edit": low=min(low,1.5); high=min(high,4.0)
    return round(max(min(low,asset["duration"]), min(high,asset["duration"])),3)
