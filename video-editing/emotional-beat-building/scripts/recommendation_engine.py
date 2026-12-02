"""Converts diagnostics into bounded, evidence-linked editorial review prompts."""
from __future__ import annotations
PROMPTS = {
"EMOTIONAL_GAP":"Review the interval in playback. Is the pause intentional, or should a meaningful emotional beat be annotated?",
"UNEXPLAINED_EMOTIONAL_REVERSAL":"Check story information, performance and cut order. Add a rationale if the contrast is deliberate; otherwise test an intermediate beat or alternate ordering.",
"INTENSITY_SPIKE":"Compare a gradual build, a held reaction and the abrupt change. Keep the abrupt version when it serves the intended dramatic turn.",
"VALENCE_REVERSAL":"Check whether the tonal turn is motivated by story information, performance or audiovisual counterpoint rather than relying on the profile numbers.",
"REPEATED_PEAKS":"Assess whether repeated maximum-intensity moments accumulate meaning or reduce the distinctiveness of the principal peak.",
"LOW_ANNOTATION_COVERAGE":"Review unannotated sections. Add beats only where meaningful emotional changes occur; do not fill every second for completeness.",
"FLAT_INTENSITY_WITH_MOOD_CHANGES":"Check whether intensity should remain constant across these different emotional states, or whether the scale is being used as a proxy for emotion category.",
"ENDING_WITHOUT_ANNOTATED_RELEASE":"Review the final moments against the declared resolution. If unresolved tension is intentional, change the declared intention rather than forcing a release.",
"UNANNOTATED_PERFORMANCE":"Review footage for observable pauses, reactions, gestures or delivery changes. Do not invent cues that are not present.",
"AUDIOVISUAL_COUNTERPOINT":"Play the passage with and without the counterpoint element and assess whether the contrast is legible and purposeful."
}
def build_recommendations(findings: list[dict]) -> list[dict]:
    return [{"finding_code": f["code"], "severity": f["severity"],
             "editorial_prompt": PROMPTS.get(f["code"], "Review this finding in its sequence context."),
             "evidence": f["evidence"]} for f in findings]
