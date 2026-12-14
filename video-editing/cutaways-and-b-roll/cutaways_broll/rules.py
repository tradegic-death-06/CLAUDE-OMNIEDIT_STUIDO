"""Per-pair rules: purpose fit, continuity, provenance, hold fit, technical, and the integrity gate."""
from __future__ import annotations

from .util import clamp01

# need -> [(purpose, fit)]. Working-practice mapping, not a standard.
PURPOSE_FIT = {
    "show_process": (("action_coverage", 1.0), ("explanatory", 0.6), ("detail_insert", 0.4)),
    "show_subject": (("explanatory", 1.0), ("detail_insert", 0.7), ("action_coverage", 0.5)),
    "establish_context": (("contextual", 1.0), ("emotional_atmospheric", 0.6)),
    "illustrate_concept": (("explanatory", 1.0), ("emotional_atmospheric", 0.5), ("action_coverage", 0.4)),
    "cover_edit": (("cutaway_coverage", 1.0), ("detail_insert", 0.8), ("contextual", 0.6), ("explanatory", 0.5),
                   ("action_coverage", 0.5), ("emotional_atmospheric", 0.5)),
    "show_detail": (("detail_insert", 1.0), ("explanatory", 0.6)),
    "support_mood": (("emotional_atmospheric", 1.0), ("contextual", 0.6)),
}
PREFERRED_SHOTS = {
    "establish_context": {"wide", "extreme_wide", "aerial"},
    "show_detail": {"close_up", "extreme_close_up", "macro", "insert"},
    "show_process": {"medium", "close_up", "wide", "pov"},
}
SUGGESTED_SHOT = {
    "establish_context": "wide or aerial establishing shot",
    "show_detail": "close-up, macro or insert",
    "show_process": "medium shot of the action",
    "show_subject": "medium or close shot of the subject",
    "illustrate_concept": "explanatory shot or graphic",
    "support_mood": "atmospheric wide or slow detail",
    "cover_edit": "neutral cutaway that does not repeat the A-roll framing",
    "unspecified": "shot matching the topic",
}
KIND_BASE = {"actual": 1.0, "archive": 0.9, "stock": 0.6, "reconstruction": 0.45, "ai_generated": 0.35}
DEFECT_PENALTY = 0.15


def purpose_fit(segment: dict, asset: dict) -> tuple[float | None, list[str]]:
    table = PURPOSE_FIT.get(segment["need_type"])
    if not table or not asset["purpose"]:
        return None, []
    notes = []
    best = max((fit for p, fit in table if p in asset["purpose"]), default=0.2)
    pref = PREFERRED_SHOTS.get(segment["need_type"])
    if pref and asset["shot_type"]:
        if asset["shot_type"] in pref:
            pass
        else:
            best *= 0.8
            notes.append(f"shot type '{asset['shot_type']}' is not the usual choice for {segment['need_type']}")
    return round(clamp01(best), 4), notes


def _same_place(a: str, b: str) -> bool:
    if a == b:
        return True
    ta, tb = set(a.split()), set(b.split())
    return bool(ta and tb and len(ta & tb) / len(ta | tb) >= 0.5)


def continuity(segment: dict, asset: dict) -> tuple[float | None, list[str], list[str]]:
    """Compare only the fields both sides supply. Nothing comparable -> None (excluded)."""
    compared, penalty = 0, 0.0
    notes, treatments = [], []
    if segment["location"] and asset["location"]:
        compared += 1
        if not _same_place(segment["location"], asset["location"]):
            by_design = segment["need_type"] in ("establish_context", "illustrate_concept", "support_mood")
            penalty += 0.25 if by_design else 0.45
            notes.append(f"location differs ('{asset['location']}' vs '{segment['location']}')")
            treatments.append("label_location_change")
    if segment["time_of_day"] and asset["time_of_day"]:
        compared += 1
        if segment["time_of_day"] != asset["time_of_day"]:
            penalty += 0.25
            notes.append("time of day differs")
    sd, ad = segment["screen_direction"], asset["screen_direction"]
    if sd and ad:
        compared += 1
        if {sd, ad} == {"left_to_right", "right_to_left"}:
            penalty += 0.25
            notes.append("screen direction is opposite")
            treatments.append("flip_horizontal_if_no_text_or_choose_other")
    if segment["continuity_group"] and asset["continuity_group"]:
        compared += 1
        if segment["continuity_group"] != asset["continuity_group"]:
            penalty += 0.2
            notes.append("continuity group differs")
    if not compared:
        return None, notes, treatments
    return round(clamp01(1.0 - penalty), 4), notes, treatments


def provenance(asset: dict) -> float | None:
    parts = []
    if asset["footage_kind"]:
        parts.append(KIND_BASE[asset["footage_kind"]])
    if asset["verified_context"] is not None:
        parts.append(1.0 if asset["verified_context"] else 0.4)
    return round(sum(parts) / len(parts), 4) if parts else None


def technical(asset: dict) -> float | None:
    quality = asset["technical_quality"]
    defects = [d for d in asset["defects"] if d != "watermark"]
    if quality is None and not defects:
        return None
    base = 0.8 if quality is None else quality
    return round(clamp01(base - DEFECT_PENALTY * len(defects)), 4)


def hold_fit(window_length: float, asset: dict) -> float:
    usable = asset["usable_duration"]
    ratio = usable / window_length if window_length > 0 else 0.0
    if ratio < 0.5:
        return 0.0
    return round(min(1.0, ratio), 4)


def integrity(segment: dict, asset: dict) -> dict:
    """Return {'blocked': [...], 'warnings': [...], 'treatments': [...]}. A gate, not a score."""
    blocked, warnings, treatments = [], [], []
    kind, verified, claim = asset["footage_kind"], asset["verified_context"], segment["claim_type"]
    if asset["rights"] == "restricted":
        blocked.append("rights are marked restricted")
    elif asset["rights"] in (None, "unknown"):
        warnings.append("rights status is not confirmed")
        treatments.append("confirm_rights_before_delivery")
    if "watermark" in asset["defects"]:
        blocked.append("burned-in watermark makes the clip undeliverable")
    if claim == "allegation":
        if kind not in ("actual", "archive") or verified is not True:
            blocked.append("an allegation needs verified actual or archive footage "
                           f"(kind={kind or 'unknown'}, verified_context={verified})")
    elif claim == "specific_event":
        if verified is not True:
            warnings.append("segment describes a specific event but the footage context is not verified")
            treatments.append("verify_context_with_source")
        if kind in ("stock", "reconstruction", "ai_generated"):
            warnings.append(f"{kind.replace('_', ' ')} footage under a specific-event claim could be read as the real event")
        if kind is None:
            warnings.append("footage kind is unknown for a specific-event claim")
    if kind == "stock" and claim in ("specific_event",):
        treatments.append("disclose_stock_footage")
    if kind == "reconstruction":
        treatments.append("disclose_reconstruction")
    if kind == "ai_generated":
        treatments.append("disclose_ai_generated")
    return {"blocked": blocked, "warnings": warnings, "treatments": list(dict.fromkeys(treatments))}
