import pytest
from scripts.timeline_engine import normalize_project

def test_shared_timeline_is_accepted_by_jl_adapter():
    result = normalize_project({"title":"Shared","duration":2,"frame_rate":24,"shots":[{"id":"a","start":0,"end":1},{"id":"b","start":1,"end":2}]})
    assert result["duration_seconds"] == 2
    assert result["shots"][1]["start_seconds"] == 1

def test_jl_still_requires_title_and_duration():
    base={"duration":2,"shots":[{"id":"a","start":0,"end":1},{"id":"b","start":1,"end":2}]}
    with pytest.raises(ValueError,match="title must"):
        normalize_project(base)
    base["title"]="Shared"
    base.pop("duration")
    with pytest.raises(ValueError,match="duration"):
        normalize_project(base)

def test_jl_rejects_out_of_order_shared_shots():
    with pytest.raises(ValueError,match="ordered"):
        normalize_project({"title":"Shared","duration":2,"shots":[{"id":"b","start":1,"end":2},{"id":"a","start":0,"end":1}]})
