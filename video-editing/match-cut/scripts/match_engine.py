"""Annotation-driven match analysis; no video/audio decoding."""
from __future__ import annotations

import math
from typing import Any

from . import rules
from .common_adapter import adapt_timeline
from .profiles import DIMS, resolve_settings
from .rules import colours, jac, num, point, vec  # noqa: F401  (public helpers)
from .validation import validate_sequence

SCHEMA_VERSION = "2.0"
KIND_GROUPS = {"continuity": ("action", "direction", "eyeline", "subject"),
               "graphic": ("graphic", "composition", "colour"),
               "conceptual": ("conceptual", "audio")}
LIMITATIONS = (
    "Scores use supplied annotations only; no media is decoded.",
    "Conceptual meaning and intent require human judgement.",
    "A weighted score can hide a single bad dimension; check critical_failures and each dimension.",
    "Reframe numbers assume the matched element is the annotated centre and scale; check them in the editor.",
)


def _dim(score: float, code: str, evidence: Any) -> dict[str, Any]:
    return {"status": "available", "score": round(max(0.0, min(1.0, score)), 4), "reason_code": code,
            "evidence": evidence}


def _unknown() -> dict[str, Any]:
    return {"status": "unknown", "score": None, "reason_code": "MISSING_FEATURES", "evidence": "No paired annotations"}


def compare(a: dict[str, Any], b: dict[str, Any], tol: float = 0.35) -> dict[str, dict[str, Any]]:
    """Score every dimension for the boundary between shots ``a`` and ``b``."""
    x, y = a.get("features", {}), b.get("features", {})
    d: dict[str, dict[str, Any]] = {}
    for name, key, code in (("graphic", "shape_tags", "GRAPHIC_TAG_OVERLAP"), ("subject", "subject_ids", "SUBJECT_ID_OVERLAP"),
                            ("conceptual", "semantic_tags", "ANNOTATED_CONCEPT_OVERLAP"),
                            ("audio", "audio_motifs", "ANNOTATED_AUDIO_MOTIF_OVERLAP")):
        p, q = x.get(key), y.get(key)
        d[name] = _dim(rules.jac(p, q), code, {"left": p, "right": q}) if p and q else _unknown()
    parts: list[float] = []
    for value in (rules.point(x.get("center"), y.get("center")), rules.num(x.get("scale"), y.get("scale"), tol),
                  rules.framing(x.get("framing"), y.get("framing"))):
        if value is not None:
            parts.append(value)
    cx, cy = x.get("composition"), y.get("composition")
    if isinstance(cx, dict) and isinstance(cy, dict):
        parts += [rules.num(cx[k], cy[k], tol) for k in sorted(cx.keys() & cy.keys())]
    d["composition"] = _dim(sum(parts) / len(parts), "COMPOSITION_GEOMETRY",
                            "centre, scale, framing and shared descriptors") if parts else _unknown()
    v = rules.num(x.get("action_phase"), y.get("action_phase"), 0.25)
    d["action"] = _dim(v, "ACTION_PHASE_ALIGNMENT", "normalized action phase") if v is not None else _unknown()
    v = rules.vec(x.get("eyeline_vector"), y.get("eyeline_vector"))
    target = float(x["eyeline_target"] == y["eyeline_target"]) if x.get("eyeline_target") and y.get("eyeline_target") else None
    vals = [z for z in (v, target) if z is not None]
    d["eyeline"] = _dim(sum(vals) / len(vals), "EYELINE_RELATIONSHIP", "gaze vector and/or target") if vals else _unknown()
    v = rules.colours(x.get("dominant_colours"), y.get("dominant_colours"))
    d["colour"] = _dim(v, "PALETTE_SIMILARITY", "CIE76 palette difference, both directions") if v is not None else _unknown()
    v = rules.vec(x.get("motion_vector"), y.get("motion_vector"))
    d["direction"] = _dim(v, "MOTION_DIRECTION", "angle between motion vectors") if v is not None else _unknown()
    return d


def _adjustments(a: dict[str, Any], b: dict[str, Any], dims: dict[str, Any]) -> list[dict[str, Any]]:
    """Concrete changes to the incoming shot that would tighten the match."""
    x, y = a.get("features", {}), b.get("features", {})
    out: list[dict[str, Any]] = []
    params: dict[str, Any] = {}
    if x.get("center") and y.get("center"):
        dx, dy = x["center"][0] - y["center"][0], x["center"][1] - y["center"][1]
        if math.hypot(dx, dy) > rules.POSITION_FREE:
            params["position_offset"] = [round(dx, 3), round(dy, 3)]
    if x.get("scale") and y.get("scale"):
        ratio = x["scale"] / y["scale"]
        if abs(ratio - 1) > 0.1:
            params["scale_factor"] = round(ratio, 3)
    if params:
        reason = "Align the matched element's position and size across the cut."
        if params.get("scale_factor", 1) > 1.25:
            reason += " A scale-up above 1.25 loses resolution; reframe in camera or use a higher-resolution source."
        out.append({"type": "reframe_incoming", "parameters": params, "reason": reason})
    if dims["colour"]["status"] == "available" and dims["colour"]["score"] < 0.6 and x.get("dominant_colours") \
            and y.get("dominant_colours"):
        out.append({"type": "grade_incoming_toward_outgoing",
                    "parameters": {"palette_delta_e": round(rules.palette_distance(x["dominant_colours"], y["dominant_colours"]), 1)},
                    "reason": "The palettes differ; grade or add a colour bridge."})
    if x.get("motion_vector") and y.get("motion_vector"):
        angle = rules.angle_between(x["motion_vector"], y["motion_vector"])
        if angle is not None and angle >= rules.DIRECTION_FULL_DEG:
            out.append({"type": "flip_incoming_horizontally", "parameters": {"motion_angle_deg": round(angle, 1)},
                        "reason": "Motion reverses across the cut; flip only if the shot has no text, logos or geography."})
    if dims["action"]["status"] == "available" and dims["action"]["score"] < 0.4:
        out.append({"type": "slip_incoming_action_phase",
                    "parameters": {"phase_delta": round(y["action_phase"] - x["action_phase"], 3)},
                    "reason": "Action phases differ; choose an incoming frame at the outgoing phase."})
    return out


def _diagnostics(a: dict[str, Any], b: dict[str, Any], dims: dict[str, Any], score: float, confidence: float,
                 failures: list[str], d: dict[str, Any], hold: float | None) -> list[dict[str, str]]:
    diag: list[dict[str, str]] = []

    def add(code: str, severity: str, message: str) -> None:
        diag.append({"code": code, "severity": severity, "message": message})
    enough = confidence >= d["minimum_confidence"]
    if not enough:
        add("LOW_EVIDENCE_COVERAGE", "warning", "Insufficient annotated feature weight.")
    if enough and score < d["weak_threshold"]:
        add("WEAK_MATCH", "review", "Available metadata shows limited correspondence.")
    if enough and score >= d["strong_threshold"]:
        add("STRONG_MATCH", "info", "Metadata shows strong correspondence; verify in playback.")
    for name in failures:
        add("CRITICAL_MISMATCH", "review", f"{name} scores {dims[name]['score']:.2f}, below the critical floor "
                                           f"{d['critical_floor']}; the aggregate does not excuse it.")
    if dims["action"]["status"] == "available" and dims["action"]["score"] < 0.4:
        add("ACTION_PHASE_MISMATCH", "review", "Action phases differ; inspect cut timing.")
    if dims["direction"]["status"] == "available" and dims["direction"]["score"] < 0.05:
        add("DIRECTION_REVERSAL", "review", "Motion vectors oppose; verify axis and intent.")
    x, y = a.get("features", {}), b.get("features", {})
    if x.get("eyeline_target") and y.get("eyeline_target") and x["eyeline_target"] != y["eyeline_target"]:
        add("EYELINE_TARGET_CHANGE", "info", "Annotated eyeline targets differ.")
    if x.get("subject_ids") and y.get("subject_ids") and not set(x["subject_ids"]) & set(y["subject_ids"]):
        add("SUBJECT_ID_CHANGE", "info", "No subject appears in both shots; fine for a graphic or conceptual match.")
    if hold is not None and hold < d["minimum_outgoing_s"]:
        add("SHORT_OUTGOING_SHOT", "warning", f"The outgoing shot runs {hold:.2f} s; a match needs about "
                                              f"{d['minimum_outgoing_s']:g} s to be read.")
    if a.get("intentional_contrast") or b.get("intentional_contrast"):
        add("INTENTIONAL_CONTRAST", "info", "Low continuity may be purposeful.")
    if any(v["status"] == "unknown" for v in dims.values()):
        add("MISSING_FEATURES", "info", "Unknown dimensions were excluded from scoring.")
    return diag


def analyze_sequence(s: Any, settings: dict[str, Any] | None = None, profile_name: str = "balanced") -> dict[str, Any]:
    """Validate ``s`` and score every adjacent boundary. Raises ``ValueError`` for bad input or settings."""
    s = adapt_timeline(s)
    errors = validate_sequence(s)
    if errors:
        raise ValueError("; ".join(errors))
    cfg = resolve_settings(settings)
    if profile_name not in cfg["profiles"]:
        raise ValueError("unknown profile: " + profile_name)
    d, profile = cfg["defaults"], cfg["profiles"][profile_name]
    weights, critical = profile["weights"], profile["critical"]
    total = sum(weights.values())
    shots = s["shots"]
    out = []
    for i, (a, b) in enumerate(zip(shots, shots[1:])):
        dims = compare(a, b, d["numeric_tolerance"])
        usable = [(v["score"], weights.get(k, 0)) for k, v in dims.items()
                  if v["status"] == "available" and weights.get(k, 0) > 0]
        represented = sum(w for _, w in usable)
        score = sum(v * w for v, w in usable) / represented if represented else 0.0
        confidence = represented / total
        failures = [k for k in critical if dims[k]["status"] == "available" and dims[k]["score"] < d["critical_floor"]]
        contrast = bool(a.get("intentional_contrast") or b.get("intentional_contrast"))
        if confidence < d["minimum_confidence"]:
            verdict = "insufficient_evidence"
        elif failures:
            verdict = "critical_mismatch"
        elif score >= d["strong_threshold"]:
            verdict = "strong_match"
        elif score >= d["weak_threshold"]:
            verdict = "workable"
        else:
            verdict = "weak_match"
        if contrast and verdict in ("weak_match", "critical_mismatch"):
            verdict = "contrast_by_design"
        sums = {kind: sum(dims[k]["score"] * weights.get(k, 0) for k in group
                          if dims[k]["status"] == "available" and dims[k]["score"] >= d["strong_dimension"])
                for kind, group in KIND_GROUPS.items()}
        kind = max(sums, key=lambda k: (sums[k], k)) if any(v > 0 for v in sums.values()) else None
        strong = sorted(k for k in DIMS if dims[k]["status"] == "available" and dims[k]["score"] >= d["strong_dimension"])
        t0, t1 = a.get("time_seconds"), b.get("time_seconds")
        hold = t1 - t0 if t0 is not None and t1 is not None else None
        out.append({"boundary": a["id"] + " -> " + b["id"], "left_shot_id": a["id"], "right_shot_id": b["id"],
                    "overall_score": round(score, 4), "confidence": round(confidence, 4), "verdict": verdict,
                    "match_kind": kind, "strong_dimensions": strong, "critical_failures": failures,
                    "dimensions": dims, "adjustments": _adjustments(a, b, dims),
                    "diagnostics": _diagnostics(a, b, dims, score, confidence, failures, d, hold)})
    counts: dict[str, int] = {}
    for c in out:
        counts[c["verdict"]] = counts.get(c["verdict"], 0) + 1
    ranked = sorted(out, key=lambda c: (-c["overall_score"] * (c["confidence"] >= d["minimum_confidence"]), c["boundary"]))
    return {"schema_version": SCHEMA_VERSION, "title": s["title"], "profile": profile_name,
            "candidate_count": len(out), "candidates": out,
            "summary": {"verdict_counts": dict(sorted(counts.items())),
                        "mean_score": round(sum(c["overall_score"] for c in out) / len(out), 4),
                        "best_boundary": ranked[0]["boundary"] if ranked else None},
            "limitations": list(LIMITATIONS)}
