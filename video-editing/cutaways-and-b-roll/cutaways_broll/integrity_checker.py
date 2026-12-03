"""Editorial integrity gates for contextual and evidentiary footage."""
EVIDENCE_TERMS={"proves","demonstrates","caused","responsible","guilty","committed","confirms"}
def inspect_integrity(asset: dict, segment: dict) -> list[str]:
    warnings=[]
    if not asset.get("verified_context", False):
        warnings.append("context not marked as verified; do not present as factual evidence")
    if asset.get("illustrative_only", False):
        warnings.append("illustrative footage; label or contextualize where viewers could mistake it for actual events")
    claim=(segment.get("claim_type") or "").lower()
    if claim in EVIDENCE_TERMS and not asset.get("verified_context", False):
        warnings.append("high-risk claim context requires independently verified, directly relevant footage")
    if asset.get("reconstruction", False):
        warnings.append("reconstruction metadata present; disclose reconstruction when material")
    return warnings
