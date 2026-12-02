"""Analyse simultaneous audio intervals without claims about mix quality."""
from itertools import combinations
def analyze_audio_overlaps(audio_segments,tolerance=0.001):
    overlaps=[]
    for a,b in combinations(audio_segments,2):
        start=max(a["start_seconds"],b["start_seconds"]); end=min(a["end_seconds"],b["end_seconds"])
        if end-start>tolerance: overlaps.append({"a":a["id"],"b":b["id"],"start_seconds":round(start,6),"end_seconds":round(end,6),"duration_seconds":round(end-start,6),"kinds":[a["kind"],b["kind"]],"tracks":[a["track"],b["track"]],"speaker_ids":[a.get("speaker_id"),b.get("speaker_id")]})
    return {"overlap_count":len(overlaps),"overlaps":overlaps,"policy":"Temporal overlap does not establish masking, phase problems or poor intelligibility."}
