from scripts.match_engine import analyze_sequence

def test_shared_timeline_is_accepted_by_match_adapter():
    settings={"profiles":{"balanced":{"weights":{"graphic":1}}}}
    result=analyze_sequence({"title":"Shared","duration":2,"shots":[{"id":"a","start":0,"end":1,"features":{"shape_tags":["circle"]}},{"id":"b","start":1,"end":2,"features":{"shape_tags":["circle"]}}]},settings)
    assert result["title"]=="Shared"
    assert result["candidate_count"]==1

def test_legacy_time_only_match_input_remains_supported():
    from scripts.common_adapter import adapt_timeline
    value={"title":"Legacy","shots":[{"id":"a","time_seconds":0},{"id":"b","time_seconds":1}]}
    assert adapt_timeline(value) is value
