"""Timeline integrity and overlap calculations."""
from itertools import combinations
def inspect_timeline(timeline,tolerance=0.001):
    shots=timeline["picture_clips"]; audio=timeline["audio_segments"]; findings=[]; overlaps=[]
    for a,b in zip(shots,shots[1:]):
        delta=b["start_seconds"]-a["end_seconds"]
        if delta>tolerance: findings.append({"code":"PICTURE_GAP","severity":"warning","clip_ids":[a["id"],b["id"]],"gap_seconds":round(delta,6),"message":"Gap between adjacent picture clips; confirm intentionality."})
        elif delta < -tolerance: findings.append({"code":"PICTURE_OVERLAP","severity":"warning","clip_ids":[a["id"],b["id"]],"overlap_seconds":round(-delta,6),"message":"Adjacent picture clips overlap; confirm compositing or transition intent."})
    start=min(s["start_seconds"] for s in shots); end=max(s["end_seconds"] for s in shots)
    for a,b in combinations(audio,2):
        duration=min(a["end_seconds"],b["end_seconds"])-max(a["start_seconds"],b["start_seconds"])
        if duration>tolerance: overlaps.append({"segment_ids":[a["id"],b["id"]],"kinds":[a["kind"],b["kind"]],"tracks":[a["track"],b["track"]],"overlap_seconds":round(duration,6),"same_track":a["track"]==b["track"],"dialogue_pair":a["kind"]==b["kind"]=="dialogue"})
    for a in audio:
        if a["start_seconds"]<start-tolerance or a["end_seconds"]>end+tolerance: findings.append({"code":"AUDIO_OUTSIDE_SEQUENCE","severity":"warning","segment_id":a["id"],"message":"Audio extends beyond supplied picture-sequence bounds."})
    for o in overlaps:
        if o["dialogue_pair"]: findings.append({"code":"MULTI_DIALOGUE_OVERLAP","severity":"warning","segment_ids":o["segment_ids"],"message":"Dialogue segments overlap; review turn-taking and intelligibility."})
        elif o["same_track"]: findings.append({"code":"SAME_TRACK_AUDIO_OVERLAP","severity":"info","segment_ids":o["segment_ids"],"message":"Audio segments overlap on one track; verify intended layering."})
    return {"picture_bounds":{"start_seconds":start,"end_seconds":end,"duration_seconds":end-start},"audio_overlaps":overlaps,"findings":findings}
