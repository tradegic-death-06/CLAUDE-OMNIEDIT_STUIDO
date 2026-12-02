"""Compare proposed lead/tail values against measured transitions."""
def compare_candidate_offsets(transitions,candidates):
    indexed={(t["from_clip"],t["to_clip"]):t for t in transitions}; rows=[]
    for c in candidates:
        key=(c.get("from_clip"),c.get("to_clip")); actual=indexed.get(key)
        if actual is None or actual["classification"]=="no_picture_boundary": rows.append({"from_clip":key[0],"to_clip":key[1],"valid_boundary":False,"note":"Candidate does not reference a valid adjacent picture boundary."}); continue
        lead=float(c["lead_seconds"]); tail=float(c["tail_seconds"])
        rows.append({"from_clip":key[0],"to_clip":key[1],"valid_boundary":True,"candidate_lead_seconds":lead,"candidate_tail_seconds":tail,"measured_lead_seconds":actual["incoming_audio_lead_seconds"],"measured_tail_seconds":actual["outgoing_audio_tail_seconds"],"lead_delta_seconds":round(lead-actual["incoming_audio_lead_seconds"],6),"tail_delta_seconds":round(tail-actual["outgoing_audio_tail_seconds"],6),"note":c.get("note","Compare the alternative in playback; no artistic ranking is inferred.")})
    return rows
