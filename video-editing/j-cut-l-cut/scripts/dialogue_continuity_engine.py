"""Dialogue handoff and reaction-coverage checks from explicit annotations."""
def analyze_dialogue(transitions,audio_segments):
    dialogue=[a for a in audio_segments if a["kind"]=="dialogue"]; rows=[]
    for t in transitions:
        if t["classification"]=="no_picture_boundary": continue
        cut=t["picture_cut_seconds"]
        outgoing=[a for a in dialogue if a["clip_id"]==t["from_clip"] and a["start_seconds"]<cut<a["end_seconds"]]
        incoming=[a for a in dialogue if a["clip_id"]==t["to_clip"] and a["start_seconds"]<cut<a["end_seconds"]]
        rows.append({"from_clip":t["from_clip"],"to_clip":t["to_clip"],"picture_cut_seconds":cut,"outgoing_speakers":sorted({a.get("speaker_id","unknown") for a in outgoing}),"incoming_speakers":sorted({a.get("speaker_id","unknown") for a in incoming}),"outgoing_dialogue_segment_ids":[a["id"] for a in outgoing],"incoming_dialogue_segment_ids":[a["id"] for a in incoming],"dialogue_handoff_overlap":bool(outgoing and incoming),"review_note":"Check line meaning, turn-taking, listener reaction, sync and intelligibility in playback."})
    return {"dialogue_segment_count":len(dialogue),"boundaries":rows}
