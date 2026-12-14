"""Concrete, human-readable treatments keyed by code."""
from __future__ import annotations

TREATMENTS = {
    "disclose_stock_footage": "Label the shot as stock or archive footage (for example a 'Stock footage' lower third) so it is not read as the actual event.",
    "disclose_reconstruction": "Disclose that the shot is a reconstruction (on-screen label or narration).",
    "disclose_ai_generated": "Disclose that the shot is AI-generated; do not present it as real footage.",
    "verify_context_with_source": "Confirm with the source that this clip shows what the narration says before locking picture.",
    "confirm_rights_before_delivery": "Confirm the licence or release for this clip before export.",
    "label_location_change": "The B-roll place differs from the A-roll place; keep the narration clear about the change or pick a same-location clip.",
    "flip_horizontal_if_no_text_or_choose_other": "Screen direction is opposite. Flip the clip only if it has no text, logos or handedness cues; otherwise choose another clip.",
}


def describe(code: str) -> str:
    return TREATMENTS.get(code, code.replace("_", " "))


def defect_treatment(defect: str) -> str:
    return {"shaky": "stabilise the clip or choose a steadier take", "out_of_focus": "use a sharper take or trim to the in-focus part",
            "noisy": "denoise or choose a cleaner take", "wrong_aspect": "reframe or choose a clip with the project aspect ratio",
            "interlaced": "deinterlace before use", "clipped_highlights": "regrade to recover highlights or choose another take"
            }.get(defect, defect)
