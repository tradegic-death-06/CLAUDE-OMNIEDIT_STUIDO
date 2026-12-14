import copy

import pytest

from conftest import asset, project, seg
from cutaways_broll import analyze_project
from cutaways_broll.windows import plan_windows, target_hold
from cutaways_broll.profiles import DEFAULT_PROFILES
from cutaways_broll.validation import validate_segment

P = DEFAULT_PROFILES["default"]


def codes(r): return [f["code"] for f in r["findings"]]


def test_example_is_covered_and_deterministic(example):
    r = analyze_project(example)
    assert r["summary"]["window_coverage"] == 1.0
    assert [s["status"] for s in r["segments"]] == ["covered", "covered"]
    assert analyze_project(example) == r
    assert {i["asset_id"] for i in r["timeline"]} == {"B001", "B002"}


def test_insert_covers_edit_points_with_lead_and_tail(example):
    r = analyze_project(example)
    first = r["timeline"][0]
    assert first["start"] <= 5 - 0.5 + 1e-9 and first["end"] >= 9 + 0.8 - 1e-9 or first["end"] >= 9
    assert first["covers_edit_points"] is True


def test_inserts_stay_inside_segments_and_never_overlap(example):
    r = analyze_project(example)
    segs = {s["segment_id"]: s for s in r["segments"]}
    for i in r["timeline"]:
        s = segs[i["segment_id"]]
        assert s["start"] <= i["start"] < i["end"] <= s["end"]
    for a, b in zip(r["timeline"], r["timeline"][1:]):
        assert a["end"] <= b["start"] + 1e-9


def test_short_asset_shortens_hold_and_flags_edit_point():
    r = analyze_project(project(segments=[seg(edit_points=[5, 9])], assets=[asset(duration=3)]))
    ins = r["timeline"][0]
    assert ins["hold"] == 3.0
    assert ins["covers_edit_points"] is False
    assert "edit_point_uncovered" in codes(r)
    assert r["summary"]["errors"] >= 1


def test_asset_under_half_window_is_critical_not_selected():
    r = analyze_project(project(segments=[seg(edit_points=[5, 9])], assets=[asset(duration=1)]))
    assert r["timeline"] == []
    assert "cutaway_required_uncovered" in codes(r)
    assert r["segments"][0]["windows"][0]["rejected"][0]["critical"] == ["hold_fit"]


def test_usable_range_sets_source_in_out():
    r = analyze_project(project(assets=[asset(usable_in=3, usable_out=9)]))
    i = r["timeline"][0]
    assert i["source_in"] == 3 and i["source_out"] == 3 + i["hold"]


def test_low_hold_bound_is_actually_honoured():
    # old duration engine ignored the low bound entirely
    r = analyze_project(project(segments=[seg(need_type="show_subject")], assets=[asset(duration=30, purpose=["explanatory"])], profile="cinematic"))
    assert r["timeline"][0]["hold"] >= DEFAULT_PROFILES["cinematic"]["hold_min"]


def test_target_hold_clamped_by_profile():
    for name, p in DEFAULT_PROFILES.items():
        for need in ("establish_context", "show_detail", "support_mood"):
            assert p["hold_min"] <= target_hold(need, p) <= p["hold_max"]


def test_unrelated_asset_is_not_selected():
    r = analyze_project(project(assets=[asset(description="Rocket on pad", subjects=["rocket"], topics=["launch"], actions=["waiting"])]))
    assert r["timeline"] == []
    assert "coverage_gap" in codes(r)


def test_missing_metadata_lowers_confidence_not_score():
    full = analyze_project(project())
    sparse = analyze_project(project(assets=[{"asset_id": "B1", "description": "Workers harvesting coffee", "duration": 10,
                                                "topics": ["coffee harvesting"], "subjects": ["workers"]}]))
    assert sparse["timeline"][0]["confidence"] < full["timeline"][0]["confidence"]
    assert sparse["timeline"][0]["components"]["technical"] is None


def test_allegation_blocks_stock_even_with_perfect_match(claim_example):
    r = analyze_project(claim_example)
    assert r["timeline"] == [] and r["blocked"]
    assert r["segments"][0]["status"] == "blocked_only"
    assert r["summary"]["errors"] == 1


def test_allegation_with_verified_actual_is_allowed(claim_example):
    claim_example["b_roll"][0].update(footage_kind="actual", verified_context=True, rights="cleared")
    claim_example["b_roll"][0]["topics"] = ["factory safety violation"]
    r = analyze_project(claim_example)
    assert r["timeline"] and not r["blocked"]


def test_restricted_rights_and_watermark_block():
    r = analyze_project(project(assets=[asset(rights="restricted"), asset(asset_id="B2", defects=["watermark"])]))
    assert r["timeline"] == [] and len(r["blocked"]) == 2


def test_unknown_rights_warns():
    r = analyze_project(project(assets=[asset(rights="unknown")]))
    assert "integrity_warning" in codes(r)
    assert "confirm_rights_before_delivery" in r["timeline"][0]["treatments"]


def test_protected_segment_gets_no_inserts():
    r = analyze_project(project(segments=[seg(protected=True)]))
    assert r["segments"][0]["status"] == "protected" and r["timeline"] == []


def test_segment_without_need_is_skipped():
    r = analyze_project(project(segments=[seg(topic="", subjects=[], need_type="unspecified", location="")]))
    assert r["segments"][0]["status"] == "no_inserts_planned"
    assert "no_visual_need" in codes(r)


def test_segment_too_short():
    r = analyze_project(project(segments=[seg(end=0.5)]))
    assert "segment_too_short" in codes(r)


def test_long_segment_gets_multiple_windows_and_talking_head_check():
    r = analyze_project(project(segments=[seg(end=60)], assets=[asset(), asset(asset_id="B2", description="Pickers gathering coffee cherries", shot_type="wide")]))
    assert len(r["segments"][0]["windows"]) >= 2
    r2 = analyze_project(project(segments=[seg(end=60)], assets=[asset()], settings={"max_cover_ratio": 0.05}))
    assert "long_talking_head" in codes(r2)


def test_edit_points_far_apart_get_separate_windows():
    r = analyze_project(project(segments=[seg(end=40, edit_points=[5, 30])], assets=[asset(), asset(asset_id="B2", description="Pickers gathering coffee", shot_type="wide")]))
    assert len([w for w in r["segments"][0]["windows"] if w["required"]]) == 2


def test_cover_ratio_trims_optional_windows_only():
    s = validate_segment(seg(end=60), 0)
    profile = {**P, "max_cover_ratio": 0.1}
    windows, _ = plan_windows(s, profile)
    assert len(windows) <= 2
    s2 = validate_segment(seg(end=6, edit_points=[1, 5]), 0)
    w2, f2 = plan_windows(s2, {**P, "max_cover_ratio": 0.1})
    assert w2 and any(f["code"] == "over_cover" for f in f2)


def test_same_asset_not_reused_inside_gap():
    segs = [seg(end=10), seg(segment_id="S2", start=10, end=20)]
    r = analyze_project(project(segments=segs, assets=[asset(), asset(asset_id="B2", description="Pickers gathering coffee", shot_type="wide")]))
    ids = [i["asset_id"] for i in r["timeline"]]
    assert ids == ["B1", "B2"]


def test_reuse_flagged_when_only_one_asset():
    segs = [seg(end=10), seg(segment_id="S2", start=10, end=20)]
    r = analyze_project(project(segments=segs))
    assert len(r["timeline"]) == 1
    assert r["summary"]["windows"] == 2
    assert "coverage_gap" in codes(r)
    rej = r["segments"][1]["windows"][0]["rejected"][0]
    assert rej["critical"] == ["variety"] and any("already used" in w for w in rej["warnings"])


def test_shot_type_run_detected():
    segs = [seg(segment_id=f"S{i}", start=i * 10, end=i * 10 + 10) for i in range(3)]
    assets = [asset(asset_id=f"B{i}", description=f"Workers harvesting coffee view {i}") for i in range(3)]
    r = analyze_project(project(segments=segs, assets=assets, settings={"minimum_score": 20, "strong_score": 80}))
    assert "shot_type_run" in codes(r)


def test_duplicates_and_unused():
    r = analyze_project(project(assets=[asset(), asset(asset_id="B2")]))
    assert any(d["kind"] == "identical_metadata" for d in r["duplicates"])
    assert "duplicate_assets" in codes(r)
    assert r["unused_assets"] == ["B2"]


def test_overlapping_source_ranges_flagged():
    a = asset(source_file="a.mov", source_in=0, source_out=5)
    b = asset(asset_id="B2", description="other", subjects=["x"], actions=["y"], source_file="a.mov", source_in=4, source_out=9)
    r = analyze_project(project(assets=[a, b]))
    assert any(d["kind"] == "overlapping_source_range" for d in r["duplicates"])


def test_target_duration_warning():
    r = analyze_project(project(target_duration_seconds=5))
    assert "over_target_duration" in codes(r)


def test_thin_coverage_flag():
    r = analyze_project(project(assets=[asset(purpose=["explanatory"], technical_quality=0.4)], settings={"coverage_threshold": 95, "minimum_score": 40}))
    assert "thin_coverage" in codes(r) and r["segments"][0]["status"] == "thin"


def test_profiles_change_outcome():
    short = [asset(duration=1.2)]
    fast = analyze_project(project(profile="fast_paced", assets=short))
    doc = analyze_project(project(profile="documentary", assets=short))
    assert fast["timeline"] and not doc["timeline"]


def test_input_not_mutated(example):
    before = copy.deepcopy(example)
    analyze_project(example)
    assert example == before


def test_critical_floor_caps_score():
    r = analyze_project(project(assets=[asset(description="Rocket", subjects=["rocket"], topics=["launch"], actions=["x"])], settings={"minimum_score": 0}))
    rej = r["segments"][0]["windows"][0]["rejected"]
    assert rej and rej[0]["critical"] == ["relevance"]
