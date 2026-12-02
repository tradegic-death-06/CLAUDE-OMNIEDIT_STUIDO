"""Converts diagnostics into bounded editorial review prompts."""
from __future__ import annotations

PROMPTS = {
    "EMOTIONAL_GAP": "Review the unannotated interval in playback. Is the pause intentional, or does an emotional beat need to be represented?",
    "UNEXPLAINED_EMOTIONAL_REVERSAL": "Check the story information, performance and cut order. Add a rationale if the contrast is deliberate; otherwise reconsider the transition.",
    "INTENSITY_SPIKE": "Compare a gradual build, a held reaction and the current abrupt change. Preserve the abrupt version if it expresses the intended dramatic turn.",
    "REPEATED_PEAKS": "Check whether repeated maximum-intensity moments create accumulation or reduce the distinctiveness of the principal peak.",
    "UNANNOTATED_PERFORMANCE": "Review the footage for relevant pauses, reactions, gestures or delivery changes. Do not invent an annotation when none is observable.",
    "AUDIOVISUAL_COUNTERPOINT": "Play the passage with and without the counterpoint element and assess whether the contrast is clear and purposeful."
}


def build_recommendations(findings: list[dict]) -> list[dict]:
    return [
        {"finding_code": item["code"], "severity": item["severity"],
         "editorial_prompt": PROMPTS.get(item["code"], "Review this finding in sequence context."),
         "evidence": item["evidence"]}
        for item in findings
    ]
