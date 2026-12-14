import copy
import json

import pytest

from conftest import ROOT, asset, project, seg
from cutaways_broll import EditorialError, analyze_project
from cutaways_broll.profiles import COMPONENTS, DEFAULT_PROFILES, load_profiles, validate_profile
from cutaways_broll.validation import validate_project


def bad(p, match):
    with pytest.raises(EditorialError, match=match):
        analyze_project(p)


def test_bool_is_not_a_number():
    bad(project(assets=[asset(duration=True)]), "duration must be a number")


def test_numeric_string_rejected():
    bad(project(assets=[asset(technical_quality="0.9")]), "technical_quality must be a number")


def test_quality_out_of_range():
    bad(project(assets=[asset(technical_quality=1.5)]), "<= 1")


def test_unknown_field_rejected_segment_and_asset():
    bad(project(segments=[seg(colour="x")]), "unknown field")
    bad(project(assets=[asset(illustrative_only=True)]), "unknown field")


def test_unknown_top_level_and_project_keys():
    p = project(); p["extra"] = 1
    bad(p, "unknown field")
    bad(project(bogus=1), "unknown field")


def test_missing_required_keys():
    bad({"project": {}, "a_roll": []}, "b_roll is required")
    bad(project(segments=[{"segment_id": "S", "start": 0}]), "end is required")
    bad(project(assets=[{"asset_id": "A", "duration": 3}]), "description is required")


def test_duplicate_ids():
    bad(project(assets=[asset(), asset()]), "duplicate asset_id")
    bad(project(segments=[seg(), seg()]), "duplicate segment_id")


def test_end_before_start():
    bad(project(segments=[seg(start=5, end=5)]), "greater than start")


def test_edit_point_outside_segment():
    bad(project(segments=[seg(edit_points=[50])]), "within the segment")


def test_overlapping_segments_rejected():
    bad(project(segments=[seg(), seg(segment_id="S2", start=10, end=20)]), "overlap")


def test_touching_segments_allowed():
    analyze_project(project(segments=[seg(), seg(segment_id="S2", start=12, end=20)]))


def test_enum_values_checked():
    bad(project(assets=[asset(purpose=["wow"])]), "unsupported value")
    bad(project(assets=[asset(footage_kind="drone")]), "footage_kind must be one of")
    bad(project(segments=[seg(need_type="zoom")]), "need_type must be one of")
    bad(project(assets=[asset(defects=["ugly"])]), "unsupported value")
    bad(project(segments=[seg(claim_type="proves")]), "claim_type must be one of")


def test_usable_range_validation():
    bad(project(assets=[asset(usable_out=11)]), "must not exceed duration")
    bad(project(assets=[asset(usable_in=5, usable_out=4)]), "greater than usable_in")


def test_source_range_needs_file_and_both_ends():
    bad(project(assets=[asset(source_in=1)]), "given together")
    bad(project(assets=[asset(source_in=1, source_out=2)]), "source_file is required")


def test_unknown_profile():
    bad(project(profile="epic"), "unsupported profile")


def test_settings_validated_and_applied():
    bad(project(settings={"hold_min": 9, "hold_max": 3}), "hold_min must not exceed")
    bad(project(settings={"nope": 1}), "unknown field")
    r = analyze_project(project(settings={"hold_min": 1.0, "hold_max": 1.5}))
    assert max(i["hold"] for i in r["timeline"]) <= 1.5


def test_synonyms_validated():
    bad(project(synonyms=["a"]), "synonyms must be an object")


def test_empty_catalogue_is_valid():
    r = analyze_project(project(assets=[], segments=[]))
    assert r["summary"]["inserts"] == 0 and r["summary"]["window_coverage"] is None


def test_profile_weights_sum_and_names():
    for p in DEFAULT_PROFILES.values():
        assert set(p["weights"]) == set(COMPONENTS)
        assert abs(sum(p["weights"].values()) - 1) < 1e-9
    with pytest.raises(EditorialError, match="exactly"):
        validate_profile({"weights": {"relevance": 1}}, "x")
    w = dict(DEFAULT_PROFILES["default"]["weights"]); w["relevance"] += .2
    with pytest.raises(EditorialError, match="sum to 1.0"):
        validate_profile({"weights": w}, "x")
    with pytest.raises(EditorialError, match="critical"):
        validate_profile({"critical": ["mood"]}, "x")
    with pytest.raises(EditorialError, match="max_candidates must be an integer"):
        validate_profile({"max_candidates": 2.5}, "x")


def test_config_file_equals_embedded_profiles():
    data = json.loads((ROOT / "config" / "broll-profiles.json").read_text())
    assert {n: validate_profile(p, n) for n, p in data["profiles"].items()} == load_profiles()


def test_custom_profile_file(tmp_path):
    p = tmp_path / "p.json"
    p.write_text(json.dumps({"profiles": {"mine": {"hold_min": 1, "hold_max": 2}}}))
    r = analyze_project(project(profile="mine"), load_profiles(p))
    assert r["project"]["profile"] == "mine"
    with pytest.raises(EditorialError, match="cannot read"):
        load_profiles(tmp_path / "missing.json")
