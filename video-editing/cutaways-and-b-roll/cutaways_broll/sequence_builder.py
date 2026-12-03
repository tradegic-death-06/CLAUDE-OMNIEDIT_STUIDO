"""Build a deterministic, non-overlapping editorial recommendation order."""
def build_sequence(recommendations: list[dict]) -> list[dict]:
    return sorted(recommendations,key=lambda r:(r["placement_start"],-r["score"],r["asset_id"]))
