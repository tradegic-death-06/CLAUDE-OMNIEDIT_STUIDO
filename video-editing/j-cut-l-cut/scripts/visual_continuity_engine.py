"""Relate picture boundaries to scene identity and declared context."""
def analyze_visual_continuity(timeline,transitions):
    clips={c["id"]:c for c in timeline["picture_clips"]}; rows=[]
    for t in transitions:
        if t["classification"]=="no_picture_boundary": continue
        a=clips[t["from_clip"]]; b=clips[t["to_clip"]]
        rows.append({"from_clip":a["id"],"to_clip":b["id"],"scene_change":t["scene_change"],"from_scene":a.get("scene_id"),"to_scene":b.get("scene_id"),"review_note":"Check eyeline, screen direction, shot scale, visual motivation and attention shift."})
    return {"boundaries":rows,"scene_change_count":sum(r["scene_change"] for r in rows)}
