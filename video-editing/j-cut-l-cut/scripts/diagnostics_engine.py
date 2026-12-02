"""Evidence-linked split-edit diagnostics."""
def diagnose(timeline,transitions,integrity,dialogue,overlaps,bridges,profile=None):
    p=profile or {}; findings=list(integrity["findings"]); long_lead=float(p.get("long_lead_review_seconds",2)); long_tail=float(p.get("long_tail_review_seconds",2.5)); short=float(p.get("short_offset_review_seconds",0.04))
    labels={"j_cut":"Incoming-associated audio leads the picture cut.","l_cut":"Outgoing-associated audio trails the picture cut.","combined_jl_cut":"Incoming audio leads and outgoing audio trails the picture cut.","straight_cut":"No qualifying incoming lead or outgoing tail is annotated."}
    for t in transitions:
        kind=t["classification"]
        if kind=="no_picture_boundary": continue
        findings.append({"code":kind.upper(),"severity":"info","transition":[t["from_clip"],t["to_clip"]],"message":labels[kind]})
        for key,limit,code in (("incoming_audio_lead_seconds",long_lead,"LONG_AUDIO_LEAD"),("outgoing_audio_tail_seconds",long_tail,"LONG_AUDIO_TAIL")):
            if t[key]>limit: findings.append({"code":code,"severity":"warning","transition":[t["from_clip"],t["to_clip"]],"duration_seconds":t[key],"message":"Split offset is comparatively long; review disclosure, relevance and intelligibility."})
        for key in ("incoming_audio_lead_seconds","outgoing_audio_tail_seconds"):
            if 0<t[key]<short: findings.append({"code":"SHORT_SPLIT_OFFSET","severity":"info","transition":[t["from_clip"],t["to_clip"]],"offset_seconds":t[key],"message":"Very short offset; check frame rounding and perceptual relevance."})
    for b in dialogue["boundaries"]:
        if b["dialogue_handoff_overlap"]: findings.append({"code":"SPEAKER_HANDOFF_OVERLAP","severity":"info","transition":[b["from_clip"],b["to_clip"]],"message":"Dialogue from both sides is annotated across the picture boundary; review turn-taking and intelligibility."})
    if bridges["bridge_count"]: findings.append({"code":"SCENE_CROSSING_AUDIO","severity":"info","count":bridges["bridge_count"],"message":"Audio continues across a declared scene change; verify whether the bridge is motivated."})
    if overlaps["overlap_count"]: findings.append({"code":"AUDIO_OVERLAP","severity":"info","count":overlaps["overlap_count"],"message":"Audio segments overlap; review category balance, perspective and masking in playback."})
    return findings
