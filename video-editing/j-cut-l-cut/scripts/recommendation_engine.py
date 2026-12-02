"""Context-aware review prompts for split edits."""
def build_recommendations(transitions: list[dict], findings: list[dict]) -> list[dict]:
    by_transition = {}
    for finding in findings:
        tid = finding.get("evidence", {}).get("transition_id")
        if tid:
            by_transition.setdefault(tid, []).append(finding["code"])
    output = []
    for tr in transitions:
        kind, tid = tr["classification"], tr["transition_id"]
        if not tr["picture_boundary_is_contiguous"]:
            continue
        if kind == "NONE" and not tr["other_audio_bridges"]:
            prompt = "Audition the straight picture-and-audio cut against a motivated J-cut and a motivated L-cut. Keep the synchronous version if an offset weakens clarity, performance or continuity."
        elif kind == "J":
            prompt = "Check whether the incoming sound gives useful anticipation without revealing information too early; compare the audio lead against the incoming picture and dialogue context."
        elif kind == "L":
            prompt = "Check whether the outgoing sound earns the time spent over the new picture, especially whether it preserves the speaker's thought or lets a reaction register without obscuring the next scene."
        elif kind == "J+L":
            prompt = "Audition the two bridges independently and together. Confirm the incoming cue is legible, the outgoing cue remains relevant, and dialogue or important effects do not compete."
        else:
            prompt = "Identify the sound's narrative source and decide whether it should function as a scene bridge, a continuous score/ambience bed or a deliberately asynchronous sound."
        output.append({"transition_id": tid, "classification": kind, "editorial_prompt": prompt,
                       "related_finding_codes": by_transition.get(tid, []),
                       "decision_rule": "Choose by playback, story information, performance, sound continuity and mix clarity; never by the J/L label alone."})
    return output
