"""Summarises declared visual and sound cues without inferring emotion from media."""
from __future__ import annotations


def analyze_audiovisual(beats: list[dict]) -> list[dict]:
    output = []
    for beat in beats:
        relationship = beat.get("audiovisual_relationship", "unspecified")
        output.append({
            "beat_id": beat["id"],
            "visual_cues": list(beat.get("visual_cues", [])),
            "sound_cues": list(beat.get("sound_cues", [])),
            "declared_relationship": relationship,
            "review_prompt": {
                "reinforces": "Check whether picture and sound reinforce the intended beat without becoming redundant.",
                "counterpoint": "Confirm that the contrast is intentional and legible in context.",
                "complicates": "Check whether the tension between picture and sound adds useful ambiguity.",
                "unspecified": "Review how image, dialogue, music, ambience and silence interact."
            }[relationship] if relationship in {"reinforces", "counterpoint", "complicates", "unspecified"} else "Review the supplied audiovisual relationship."
        })
    return output
