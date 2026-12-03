import pytest
from scripts.smash_cut_engine import analyze, InputError

def test_shared_timeline_is_accepted_by_smash_adapter():
    result = analyze({"title":"Shared","duration":2,"shots":[{"id":"a","start":0,"end":1},{"id":"b","start":1,"end":2}]})
    assert result["project"] == "Shared"
    assert result["shot_count"] == 2

def test_out_of_order_shared_shots_are_rejected_not_sorted():
    with pytest.raises(InputError,match="ordered"):
        analyze({"title":"Shared","duration":2,"shots":[{"id":"b","start":1,"end":2},{"id":"a","start":0,"end":1}]})

def test_duplicate_ids_raise_skill_error_not_traceback():
    with pytest.raises(InputError,match="Duplicate"):
        analyze({"title":"Shared","duration":2,"shots":[{"id":"a","start":0,"end":1},{"id":"a","start":1,"end":2}]})

def test_missing_title_keeps_original_smash_default():
    result=analyze({"shots":[{"id":"a","start":0,"end":1},{"id":"b","start":1,"end":2}]})
    assert result["project"]=="Untitled"
