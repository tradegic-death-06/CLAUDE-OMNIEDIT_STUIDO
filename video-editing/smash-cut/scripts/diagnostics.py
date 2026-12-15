"""Diagnostics, treatments and the recommendation sentence for one transition."""
from __future__ import annotations


def _d(code: str, severity: str, message: str) -> dict:
    return {"code": code, "severity": severity, "message": message}


def diagnose(t: dict, a: dict, b: dict, profile: dict) -> list[dict]:
    out: list[dict] = []
    parts = {k: v for k, v in t["components"].items() if v is not None}
    if t["verdict"] == "insufficient_annotation":
        out.append(_d("LOW_ANNOTATION_CONFIDENCE", "warning", "Add annotations before relying on this score."))
    if not t["reasons"] and t["verdict"] != "insufficient_annotation":
        out.append(_d("NO_EXPLICIT_CONTRAST", "info", "No explicit contrast signal was recorded."))
    if t["verdict"] == "strong_candidate" and parts and max(parts.values()) < 0.35:
        out.append(_d("DIFFUSE_CONTRAST", "warning", "The aggregate passes the threshold but no single dimension is pronounced; check that the cut reads clearly."))
    if parts.get("audio", 0) >= 0.85:
        out.append(_d("AUDIO_SHOCK_REVIEW", "warning", "Check playback level, dialogue intelligibility and accessibility; avoid relying on loudness alone."))
    delta = t["audio_loudness_delta_db"]
    if delta is not None and abs(delta) >= profile["loudness_shock_lu"]:
        way = "louder" if delta > 0 else "quieter"
        out.append(_d("LOUDNESS_SHOCK", "warning", f"Incoming shot is {abs(delta):.0f} dB {way}, at or above the profile limit of {profile['loudness_shock_lu']:g}."))
    if parts.get("visual", 0) >= 0.8 and not parts.get("tonal"):
        out.append(_d("VISUAL_ONLY_DISCONTINUITY", "info", "Visual contrast carries the transition; confirm it supports the intended beat."))
    if parts.get("emotion") and not parts.get("narrative"):
        out.append(_d("EMOTION_WITHOUT_NARRATIVE_CUE", "info", "Verify that the emotional reversal is motivated by the sequence."))
    if a["duration"] < profile["min_setup_seconds"]:
        out.append(_d("SHORT_SETUP", "info", f"Outgoing shot is {a['duration']:.2f}s; under {profile['min_setup_seconds']:g}s the viewer may not have formed an expectation to break."))
    if b["duration"] < profile["min_payoff_seconds"]:
        out.append(_d("SHORT_PAYOFF", "info", f"Incoming shot is {b['duration']:.2f}s; under {profile['min_payoff_seconds']:g}s it may not register."))
    if t["gap_before_seconds"] > 0.001:
        out.append(_d("GAP_BETWEEN_SHOTS", "warning", f"{t['gap_before_seconds']:.2f}s of unannotated time sits between these shots; the cut time is the end of the outgoing shot."))
    return out


def treatments(t: dict, a: dict, b: dict, profile: dict) -> list[str]:
    out: list[str] = []
    r = set(t["reasons"])
    if r & {"silence_to_sound", "sound_to_silence"}:
        out.append("Cut picture and sound on the same frame. Add 0.5-1.0 s of room tone before a silence so it reads as intentional rather than as a dropout.")
    if "large_loudness_delta" in r or any(d["code"] == "LOUDNESS_SHOCK" for d in t["diagnostics"]):
        out.append(f"Bring the louder side within about {profile['loudness_shock_lu']:g} dB of the quieter one, or use a short ramp, unless the shock is the point. Check dialogue intelligibility at normal listening level.")
    if any(d["code"] == "SHORT_SETUP" for d in t["diagnostics"]):
        out.append(f"Let the outgoing shot hold for about {profile['min_setup_seconds']:g}s or more so the expectation is established before it is broken.")
    if any(d["code"] == "SHORT_PAYOFF" for d in t["diagnostics"]):
        out.append(f"Hold the incoming shot for about {profile['min_payoff_seconds']:g}s or more so the payoff registers.")
    if any(d["code"] == "DIFFUSE_CONTRAST" for d in t["diagnostics"]):
        out.append("Pick one dimension (picture, sound or story) to carry the cut instead of several small changes.")
    if t["verdict"] == "weak_candidate":
        out.append("Treat as an ordinary cut; compare it against a straight continuity cut before adding contrast.")
    return out


def recommend(t: dict, profile: dict) -> str:
    v, score = t["verdict"], t["score"]
    if v == "insufficient_annotation":
        return "Collect more annotations; do not treat the score as an editorial verdict."
    if v == "strong_candidate":
        loud = (t["components"].get("audio") or 0) >= 0.85
        base = "Strong contrast candidate."
        return base + (" Audition at a controlled playback level and verify dialogue clarity, motivation and timing." if loud
                       else " Review motivation, readability, performance timing and whether abruptness serves the beat.")
    if v == "moderate_candidate":
        return f"Potential smash cut (score {score:.0f}, threshold {profile['smash_cut_threshold']:g}). Compare against a straight cut and test adjacent cut points."
    return "Likely an ordinary continuity cut. Do not force discontinuity without a clear editorial purpose."
