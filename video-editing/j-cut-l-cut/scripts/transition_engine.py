"""Classify split edits from picture and associated-audio intervals."""
from __future__ import annotations
import math
KINDS={"dialogue","ambience","music","effect","foley","other"}
def _time(value,label,minimum=0.0):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value): raise ValueError(f"{label} must be a finite number")
    value=float(value)
    if value<minimum: raise ValueError(f"{label} must be >= {minimum}")
    return value
def validate_project(project):
    if not isinstance(project,dict): raise ValueError("Project must be a JSON object")
    raw_p=project.get("picture_clips"); raw_a=project.get("audio_segments",[])
    if not isinstance(raw_p,list) or not raw_p: raise ValueError("picture_clips must be a non-empty array")
    if not isinstance(raw_a,list): raise ValueError("audio_segments must be an array")
    pictures=[]; audio=[]; pids=set(); aids=set()
    for i,raw in enumerate(raw_p):
        if not isinstance(raw,dict): raise ValueError(f"picture_clips[{i}] must be an object")
        ident=str(raw.get("id","")).strip()
        if not ident or ident in pids: raise ValueError(f"picture clip id missing or duplicated: {ident!r}")
        start=_time(raw.get("start_seconds"),f"{ident}.start_seconds"); end=_time(raw.get("end_seconds"),f"{ident}.end_seconds")
        if end<=start: raise ValueError(f"{ident}: end_seconds must be greater than start_seconds")
        pictures.append(dict(raw,id=ident,start_seconds=start,end_seconds=end)); pids.add(ident)
    pictures.sort(key=lambda x:(x["start_seconds"],x["end_seconds"],x["id"]))
    for i,raw in enumerate(raw_a):
        if not isinstance(raw,dict): raise ValueError(f"audio_segments[{i}] must be an object")
        ident=str(raw.get("id","")).strip(); clip_id=str(raw.get("clip_id","")).strip()
        if not ident or ident in aids: raise ValueError(f"audio segment id missing or duplicated: {ident!r}")
        if clip_id not in pids: raise ValueError(f"{ident}: clip_id does not reference a picture clip")
        kind=raw.get("kind")
        if kind not in KINDS: raise ValueError(f"{ident}: invalid audio kind")
        track=str(raw.get("track","")).strip()
        if not track: raise ValueError(f"{ident}: track is required")
        start=_time(raw.get("start_seconds"),f"{ident}.start_seconds"); end=_time(raw.get("end_seconds"),f"{ident}.end_seconds")
        if end<=start: raise ValueError(f"{ident}: end_seconds must be greater than start_seconds")
        audio.append(dict(raw,id=ident,clip_id=clip_id,kind=kind,track=track,start_seconds=start,end_seconds=end)); aids.add(ident)
    return {"title":str(project.get("title") or "Untitled sequence"),"frame_rate":project.get("frame_rate"),"picture_clips":pictures,"audio_segments":audio,"transition_goals":project.get("transition_goals",[]),"candidate_offsets":project.get("candidate_offsets",[])}
def classify_transitions(timeline,tolerance=0.001):
    tolerance=_time(tolerance,"boundary_tolerance_seconds"); shots=timeline["picture_clips"]; audio=timeline["audio_segments"]; result=[]
    for outgoing,incoming in zip(shots,shots[1:]):
        delta=incoming["start_seconds"]-outgoing["end_seconds"]; scene_change=outgoing.get("scene_id")!=incoming.get("scene_id")
        if abs(delta)>tolerance:
            result.append({"from_clip":outgoing["id"],"to_clip":incoming["id"],"picture_cut_seconds":incoming["start_seconds"],"classification":"no_picture_boundary","picture_gap_or_overlap_seconds":round(delta,6),"incoming_audio_lead_seconds":0.0,"outgoing_audio_tail_seconds":0.0,"incoming_audio_segment_ids":[],"outgoing_audio_segment_ids":[],"scene_change":scene_change}); continue
        cut=(outgoing["end_seconds"]+incoming["start_seconds"])/2
        inc=[a for a in audio if a["clip_id"]==incoming["id"] and a["start_seconds"]<cut-tolerance and a["end_seconds"]>cut+tolerance]
        out=[a for a in audio if a["clip_id"]==outgoing["id"] and a["start_seconds"]<cut-tolerance and a["end_seconds"]>cut+tolerance]
        lead=max([cut-a["start_seconds"] for a in inc] or [0.0]); tail=max([a["end_seconds"]-cut for a in out] or [0.0])
        j=lead>0; l=tail>0; kind="combined_jl_cut" if j and l else "j_cut" if j else "l_cut" if l else "straight_cut"
        result.append({"from_clip":outgoing["id"],"to_clip":incoming["id"],"picture_cut_seconds":round(cut,6),"classification":kind,"incoming_audio_lead_seconds":round(lead,6),"outgoing_audio_tail_seconds":round(tail,6),"incoming_audio_segment_ids":[a["id"] for a in inc],"outgoing_audio_segment_ids":[a["id"] for a in out],"incoming_kinds":sorted({a["kind"] for a in inc}),"outgoing_kinds":sorted({a["kind"] for a in out}),"scene_change":scene_change})
    return result
