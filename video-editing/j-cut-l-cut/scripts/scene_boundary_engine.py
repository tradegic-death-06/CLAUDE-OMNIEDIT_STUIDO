"""Identify audio segments crossing declared scene changes."""
def analyze_scene_bridges(timeline,transitions):
    audio=timeline["audio_segments"]; bridges=[]
    for t in transitions:
        if not t["scene_change"] or t["classification"]=="no_picture_boundary": continue
        cut=t["picture_cut_seconds"]
        for a in audio:
            if a["start_seconds"]<cut<a["end_seconds"]:
                association="outgoing" if a["clip_id"]==t["from_clip"] else "incoming" if a["clip_id"]==t["to_clip"] else "other"
                bridges.append({"transition":[t["from_clip"],t["to_clip"]],"segment_id":a["id"],"kind":a["kind"],"clip_id":a["clip_id"],"association":association,"duration_across_cut_seconds":round(min(a["end_seconds"]-cut,cut-a["start_seconds"]),6)})
    return {"bridge_count":len(bridges),"bridges":bridges}
