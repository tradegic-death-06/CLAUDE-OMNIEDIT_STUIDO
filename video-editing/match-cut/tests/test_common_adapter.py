from scripts.match_engine import analyze_sequence
from scripts.common_adapter import adapt_timeline

def test_shared_timeline_is_accepted_by_match_adapter():
    settings={"profiles":{"balanced":{"weights":{"graphic":1}}}}
    result=analyze_sequence({"title":"Shared","duration":2,"shots":[{"id":"a","start":0,"end":1,"features":{"shape_tags":["circle"]}},{"id":"b","start":1,"end":2,"features":{"shape_tags":["circle"]}}]},settings)
    assert result["title"]=="Shared"
    assert result["candidate_count"]==1

def test_legacy_time_only_match_input_remains_supported():
    value={"title":"Legacy","shots":[{"id":"a","time_seconds":0},{"id":"b","time_seconds":1}]}
    assert adapt_timeline(value) is value

def test_match_adapter_does_not_overwrite_explicit_time_seconds():
    value={"title":"Shared","duration":2,"shots":[{"id":"a","start":0,"end":1,"time_seconds":0.4},{"id":"b","start":1,"end":2,"time_seconds":1.4}]}
    result=adapt_timeline(value)
    assert result["shots"][0]["time_seconds"]==0.4
    assert result["shots"][1]["time_seconds"]==1.4

def test_match_adapter_preserves_legacy_negative_start_tolerance():
    value={"title":"Shared","duration":2,"shots":[{"id":"a","start":-0.2,"end":0.8},{"id":"b","start":0.8,"end":1.8}]}
    assert adapt_timeline(value)["shots"][0]["start"]==-0.2
