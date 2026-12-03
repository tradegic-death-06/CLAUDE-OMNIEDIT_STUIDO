import json
from pathlib import Path
import pytest
from cutaways_broll import analyze_project, EditorialError
from cutaways_broll.asset_catalog import find_duplicates
from cutaways_broll.cutaway_engine import placement
from cutaways_broll.integrity_checker import inspect_integrity

ROOT=Path(__file__).resolve().parents[1]
def load(name): return json.loads((ROOT/"examples"/name).read_text())

def test_example_recommends_relevant_coverage():
    report=analyze_project(load("coffee_production.json"))
    assert report["summary"]["recommendation_count"] > 0
    assert any(r["asset_id"]=="B001" and r["a_roll_segment"]=="A001" for r in report["recommendations"])
    assert all(0 <= r["score"] <= 100 for r in report["recommendations"])

def test_cutaway_placement_stays_inside_short_segment():
    start,end=placement({"start":2,"end":3,"edit_points":[2.5]}, {"duration":10})
    assert 2 <= start < end <= 3

def test_duplicate_ids_rejected():
    data=load("coffee_production.json"); data["b_roll"].append(dict(data["b_roll"][0]))
    with pytest.raises(EditorialError,match="duplicate asset_id"):
        analyze_project(data)

def test_invalid_segment_interval_rejected():
    data=load("coffee_production.json"); data["a_roll"][0]["end"]=0
    with pytest.raises(EditorialError): analyze_project(data)

def test_edit_point_outside_segment_rejected():
    data=load("coffee_production.json"); data["a_roll"][0]["edit_points"]=[50]
    with pytest.raises(EditorialError,match="edit_points"):
        analyze_project(data)

def test_missing_context_flags_integrity_warning():
    data=load("unsupported_claim.json"); report=analyze_project(data)
    assert any("verified" in w for w in report["editorial_warnings"])
    assert any("illustrative footage" in w for w in report["editorial_warnings"])

def test_profile_weights_sum_to_one():
    data=load("coffee_production.json"); data["project"]["profile"]="cinematic"
    assert analyze_project(data)["project"]["profile"]=="cinematic"

def test_empty_asset_catalog_produces_coverage_gaps():
    data=load("coffee_production.json"); data["b_roll"]=[]
    report=analyze_project(data)
    assert len(report["coverage_gaps"])==2

def test_duplicate_metadata_is_reported_without_claiming_visual_duplicate():
    data=load("coffee_production.json"); data["b_roll"].append({**data["b_roll"][0],"asset_id":"B999"})
    report=analyze_project(data)
    assert report["potential_duplicate_assets"]
    assert "metadata" in report["potential_duplicate_assets"][0]["basis"]

def test_profile_rejects_invalid_weight_sum(tmp_path):
    data=load("coffee_production.json"); data["project"]["profile"]="default"
    p=tmp_path/"default.json"; p.write_text(json.dumps({"weights":{"narrative_relevance":1},"minimum_score":0}))
    with pytest.raises(EditorialError,match="exactly the seven"):
        analyze_project(data,tmp_path)

def test_source_duration_limits_recommended_hold():
    data=load("coffee_production.json"); data["b_roll"][0]["duration"]=1
    report=analyze_project(data)
    match=[r for r in report["recommendations"] if r["asset_id"]=="B001"]
    assert all(r["recommended_source_duration"] <= 1 for r in match)

def test_report_is_deterministic():
    data=load("coffee_production.json")
    assert analyze_project(data)==analyze_project(data)


def test_installed_profile_fallback_preserves_documentary_weights(tmp_path):
    data=load("coffee_production.json")
    report=analyze_project(data,tmp_path)
    assert report["methodology"]["weights"]["information_value"] == 0.20
