"""Top-level deterministic editorial recommendation pipeline."""
from __future__ import annotations
import json
from pathlib import Path
from .models import EditorialError
from .asset_catalog import validate_assets, find_duplicates
from .roll_analyzer import analyze_a_roll
from .relevance_engine import relevance
from .broll_engine import intended_purpose, purpose_match
from .continuity_engine import continuity_score
from .duration_engine import recommended_duration
from .cutaway_engine import placement, is_cutaway
from .integrity_checker import inspect_integrity
from .coverage_engine import detect_gaps, covered_edit_points
from .sequence_builder import build_sequence

DEFAULT_WEIGHTS={"narrative_relevance":0.25,"editorial_purpose_match":0.20,"visual_continuity":0.15,"information_value":0.15,"shot_diversity":0.10,"duration_suitability":0.10,"technical_usability":0.05}
PROFILES={"documentary","interview","cinematic","commercial","fast_paced","default"}

def load_profile(name: str, profile_dir: str | Path | None = None) -> dict:
    if name not in PROFILES: raise EditorialError(f"unsupported profile: {name}")
    path=Path(profile_dir) / f"{name}.json" if profile_dir else Path(__file__).resolve().parent.parent / "profiles" / f"{name}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    embedded = {
        "default": {"minimum_score":35,"coverage_threshold":55,"max_candidates_per_segment":3,"weights":DEFAULT_WEIGHTS},
        "documentary": {"minimum_score":40,"coverage_threshold":60,"max_candidates_per_segment":3,"weights":{"narrative_relevance":.28,"editorial_purpose_match":.16,"visual_continuity":.18,"information_value":.20,"shot_diversity":.06,"duration_suitability":.07,"technical_usability":.05}},
        "interview": {"minimum_score":35,"coverage_threshold":55,"max_candidates_per_segment":3,"weights":{"narrative_relevance":.25,"editorial_purpose_match":.20,"visual_continuity":.18,"information_value":.12,"shot_diversity":.08,"duration_suitability":.12,"technical_usability":.05}},
        "cinematic": {"minimum_score":38,"coverage_threshold":55,"max_candidates_per_segment":3,"weights":{"narrative_relevance":.20,"editorial_purpose_match":.18,"visual_continuity":.20,"information_value":.10,"shot_diversity":.15,"duration_suitability":.12,"technical_usability":.05}},
        "commercial": {"minimum_score":42,"coverage_threshold":60,"max_candidates_per_segment":3,"weights":{"narrative_relevance":.25,"editorial_purpose_match":.22,"visual_continuity":.12,"information_value":.16,"shot_diversity":.08,"duration_suitability":.10,"technical_usability":.07}},
        "fast_paced": {"minimum_score":35,"coverage_threshold":50,"max_candidates_per_segment":3,"weights":{"narrative_relevance":.24,"editorial_purpose_match":.20,"visual_continuity":.10,"information_value":.12,"shot_diversity":.14,"duration_suitability":.15,"technical_usability":.05}}
    }
    return {"name":name, **embedded[name]}

def analyze_project(payload: dict, profile_dir: str | Path | None = None) -> dict:
    if not isinstance(payload,dict): raise EditorialError("project input must be an object")
    project=payload.get("project",{})
    if not isinstance(project,dict): raise EditorialError("project must be an object")
    title=str(project.get("title","Untitled project")).strip() or "Untitled project"
    profile_name=str(project.get("profile","default"))
    profile=load_profile(profile_name,profile_dir)
    assets=validate_assets(payload.get("b_roll",[])); segments=analyze_a_roll(payload.get("a_roll",[]))
    weights=profile.get("weights",DEFAULT_WEIGHTS)
    if set(weights)!=set(DEFAULT_WEIGHTS): raise EditorialError("profile weights must define exactly the seven scoring criteria")
    if abs(sum(float(v) for v in weights.values())-1.0)>1e-6: raise EditorialError("profile weights must sum to 1.0")
    minimum=float(profile.get("minimum_score",35))
    if not 0<=minimum<=100: raise EditorialError("profile minimum_score must be between 0 and 100")
    recommendations=[]; diversity_counts={}
    for segment in segments:
        scored=[]
        for asset in assets:
            rel=relevance(asset,segment); purpose=purpose_match(segment,asset); cont,cont_warnings=continuity_score(asset,segment)
            info=1.0 if asset.get("verified_context") else (0.65 if asset.get("purpose") else 0.45)
            diversity=1.0/(1+diversity_counts.get(asset.get("shot_type","unknown"),0)*0.35)
            duration=recommended_duration(asset,profile_name,segment); duration_fit=min(1.0,duration/max(0.1,min(asset["duration"],5.0)))
            technical=float(asset.get("technical_quality",0.7))
            parts={"narrative_relevance":rel,"editorial_purpose_match":purpose,"visual_continuity":cont,"information_value":info,"shot_diversity":diversity,"duration_suitability":duration_fit,"technical_usability":technical}
            score=round(sum(float(weights[k])*parts[k] for k in weights)*100,2)
            if score < minimum: continue
            p=intended_purpose(segment,asset)
            start,end=placement(segment,asset)
            integrity=inspect_integrity(asset,segment)
            warnings=list(dict.fromkeys(cont_warnings+integrity))
            reason=f"Metadata relevance {rel:.2f}; purpose fit {purpose:.2f}; continuity {cont:.2f}."
            scored.append({"asset_id":asset["asset_id"],"a_roll_segment":segment["segment_id"],"editorial_purpose":p,"score":score,"score_breakdown":{k:round(v*100,2) for k,v in parts.items()},"placement_start":start,"placement_end":end,"recommended_source_duration":duration,"reason":reason,"warnings":warnings,"is_cutaway_candidate":is_cutaway(asset) or segment.get("need_type")=="cover_edit"})
        scored.sort(key=lambda x:(-x["score"],x["asset_id"]))
        for item in scored[:int(profile.get("max_candidates_per_segment",3))]:
            asset=next(a for a in assets if a["asset_id"]==item["asset_id"])
            diversity_counts[asset.get("shot_type","unknown")]=diversity_counts.get(asset.get("shot_type","unknown"),0)+1
            recommendations.append(item)
    recommendations=build_sequence(recommendations)
    gaps=detect_gaps(segments,recommendations,float(profile.get("coverage_threshold",55)))
    warnings=[]
    for dup in find_duplicates(assets): warnings.append("Potential duplicate assets: "+", ".join(dup["asset_ids"]))
    for r in recommendations:
        if r["warnings"]: warnings.append(f"{r['asset_id']} → {r['a_roll_segment']}: " + "; ".join(r["warnings"]))
    return {"project":{"title":title,"profile":profile_name,"target_duration_seconds":project.get("target_duration_seconds")},"summary":{"a_roll_segments":len(segments),"b_roll_assets":len(assets),"recommendation_count":len(recommendations),"coverage_gap_count":len(gaps)},"recommendations":recommendations,"coverage_gaps":gaps,"edit_point_coverage":covered_edit_points(segments,recommendations),"potential_duplicate_assets":find_duplicates(assets),"unused_assets":[a["asset_id"] for a in assets if not any(r["asset_id"]==a["asset_id"] for r in recommendations)],"editorial_warnings":list(dict.fromkeys(warnings)),"methodology":{"weights":weights,"minimum_score":minimum,"metadata_only":True,"score_scale":"0-100; weighted normalized metadata heuristics","limitations":["No video decoding or frame inspection is performed.","No automatic speech recognition, object detection, pose tracking, or visual similarity analysis is performed.","Verified-context flags are user-supplied assertions, not independent fact checks.","Placement times are project-timeline seconds and are editorial suggestions, not NLE edit instructions."]}}
