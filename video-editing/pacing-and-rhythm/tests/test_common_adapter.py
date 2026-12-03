from scripts.timeline_engine import normalize_timeline

def test_shared_timeline_is_accepted_by_pacing_adapter():
    result = normalize_timeline({"title":"Shared","duration":2,"frame_rate":24,"shots":[{"id":"a","start":0,"end":1},{"id":"b","start":1,"end":2}]})
    assert result["duration_seconds"] == 2
    assert result["shots"][1]["end_seconds"] == 2

def test_pacing_retains_legacy_duration_and_numeric_id_tolerance():
    result=normalize_timeline({"duration_seconds":1,"shots":[{"id":1,"start_seconds":0,"end_seconds":2},{"id":2,"start_seconds":2,"end_seconds":3}]})
    assert result["shots"][0]["id"]=="1"
    assert result["end_seconds"]==3
