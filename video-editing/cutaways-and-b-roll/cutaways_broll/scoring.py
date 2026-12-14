"""Weighted score with missing-data exclusion, confidence and critical floors."""
from __future__ import annotations


def combine(components: dict[str, float | None], profile: dict) -> dict:
    """Missing components (None) are excluded from the score and lower confidence; they never count as agreement."""
    weights = profile["weights"]
    known = {k: v for k, v in components.items() if v is not None and weights[k] > 0}
    known_weight = sum(weights[k] for k in known)
    total_weight = sum(w for w in weights.values() if w > 0)
    score = (sum(weights[k] * v for k, v in known.items()) / known_weight * 100) if known_weight else 0.0
    confidence = known_weight / total_weight if total_weight else 0.0
    critical = [k for k in profile["critical"] if components.get(k) is not None
                and components[k] < profile["critical_floor"]]
    if critical:
        score = min(score, profile["minimum_score"] - 1)
    return {"score": round(score, 2), "confidence": round(confidence, 3), "critical": critical}


def grade(score: float, critical: list[str], profile: dict) -> str:
    if critical or score < profile["minimum_score"]:
        return "weak"
    return "strong" if score >= profile["strong_score"] else "usable"
