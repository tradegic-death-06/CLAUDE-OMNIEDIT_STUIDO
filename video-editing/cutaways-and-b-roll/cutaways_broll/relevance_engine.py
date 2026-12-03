"""Explainable semantic relevance scoring using supplied metadata only."""
import re
from .models import clamp

STOP = {"the","and","for","with","from","that","this","into","show","about","during","their","they","them","are","was","were","has","have","its"}
def tokens(text: str) -> set[str]:
    return {x for x in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(x)>2 and x not in STOP}
def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0

def relevance(asset: dict, segment: dict) -> float:
    topic=tokens(segment.get("topic", "") + " " + segment.get("visual_need", ""))
    description=tokens(asset.get("description", ""))
    tagset=set(asset.get("topics", [])) | set(asset.get("tags", [])) | set(asset.get("actions", [])) | set(asset.get("subjects", []))
    direct=1.0 if segment.get("topic") and segment["topic"] in tagset else 0.0
    lexical=jaccard(topic, description | {t for value in tagset for t in tokens(value)})
    subject=1.0 if set(segment.get("subjects", [])) & set(asset.get("subjects", [])) else 0.0
    return clamp(max(direct, lexical * 1.35, subject * 0.75))
