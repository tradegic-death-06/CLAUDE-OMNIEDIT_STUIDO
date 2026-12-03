"""Evidence-based J/L-cut review triggers; never score creative quality."""
DEFAULTS = {"minimum_bridge_review_seconds": 0.08, "long_bridge_review_seconds": 4.0,
            "dialogue_overlap_review": True}

def diagnose(project: dict, transitions: list[dict], settings: dict | None = None) -> list[dict]:
    cfg = {**DEFAULTS, **(settings or {})}
    findings = []
    def add(code, severity, message, evidence):
        findings.append({"code": code, "severity": severity, "message": message, "evidence": evidence})
    for tr in transitions:
        tid = tr["transition_id"]
        if not tr["picture_boundary_is_contiguous"]:
            add("NON_CONTIGUOUS_PICTURE_BOUNDARY", "warning",
                "The adjacent picture clips do not meet at a single hard-cut boundary; J/L classification was skipped.",
                {"transition_id": tid, "boundary_delta_seconds": tr["picture_boundary_delta_seconds"]})
            continue
        if tr["classification"] == "NONE" and tr["other_audio_bridges"]:
            add("UNATTRIBUTED_OR_OTHER_SOURCE_BRIDGE", "info",
                "Audio crosses the picture cut but is not attributed to either adjacent shot, so it is not labelled J or L.",
                {"transition_id": tid, "audio_segment_ids": [x["audio_segment_id"] for x in tr["other_audio_bridges"]]})
        if tr["classification"] == "J+L":
            add("COMBINED_J_AND_L_BRIDGE", "info",
                "Incoming and outgoing source audio both cross this picture cut; review whether their relationship is intentional and intelligible.",
                {"transition_id": tid, "j_audio_ids": [x["audio_segment_id"] for x in tr["j_cuts"]],
                 "l_audio_ids": [x["audio_segment_id"] for x in tr["l_cuts"]]})
        for item in tr["j_cuts"]:
            lead = item["lead"]["duration_seconds"]
            evidence = {"transition_id": tid, "audio_segment_id": item["audio_segment_id"],
                        "lead_seconds": lead, "role": item["role"]}
            if lead < cfg["minimum_bridge_review_seconds"]:
                add("VERY_SHORT_J_CUT", "info", "The incoming audio lead is very short; verify that it is perceptible and frame-accurate.", evidence)
            if lead > cfg["long_bridge_review_seconds"]:
                add("LONG_J_CUT_REVIEW", "warning", "The incoming audio begins well before the picture cut; check anticipation, context and possible premature disclosure.", evidence)
            if item["handle_sufficient"] is False:
                add("INSUFFICIENT_J_CUT_HANDLE", "warning", "The declared source pre-roll handle is shorter than the J-cut lead.", evidence | {"available_preroll_seconds": item["available_preroll_seconds"]})
        for item in tr["l_cuts"]:
            lag = item["lag"]["duration_seconds"]
            evidence = {"transition_id": tid, "audio_segment_id": item["audio_segment_id"],
                        "lag_seconds": lag, "role": item["role"]}
            if lag < cfg["minimum_bridge_review_seconds"]:
                add("VERY_SHORT_L_CUT", "info", "The outgoing audio tail is very short; verify that the overlap is intentional and audible.", evidence)
            if lag > cfg["long_bridge_review_seconds"]:
                add("LONG_L_CUT_REVIEW", "warning", "The outgoing audio continues well into the next picture; check whether the prior scene remains contextually appropriate.", evidence)
            if item["handle_sufficient"] is False:
                add("INSUFFICIENT_L_CUT_HANDLE", "warning", "The declared source post-roll handle is shorter than the L-cut tail.", evidence | {"available_postroll_seconds": item["available_postroll_seconds"]})
        if tr["incoming_audio_prelap_not_crossing_cut"]:
            add("PRELAP_DOES_NOT_CROSS_PICTURE_CUT", "info",
                "Incoming-source audio begins early but ends at or before the picture cut; it is a prelap cue, not a complete J-cut bridge.",
                {"transition_id": tid, "audio_segment_ids": tr["incoming_audio_prelap_not_crossing_cut"]})
        if cfg["dialogue_overlap_review"]:
            j_dialogue = [x for x in tr["j_cuts"] if x["role"] in {"dialogue", "voiceover"}]
            l_dialogue = [x for x in tr["l_cuts"] if x["role"] in {"dialogue", "voiceover"}]
            if j_dialogue and l_dialogue:
                add("DIALOGUE_BRIDGE_INTELLIGIBILITY_REVIEW", "warning",
                    "Dialogue from both sides of the cut overlaps; inspect intelligibility, speaker priority and mix automation in playback.",
                    {"transition_id": tid,
                     "incoming_dialogue_ids": [x["audio_segment_id"] for x in j_dialogue],
                     "outgoing_dialogue_ids": [x["audio_segment_id"] for x in l_dialogue]})
    return findings
