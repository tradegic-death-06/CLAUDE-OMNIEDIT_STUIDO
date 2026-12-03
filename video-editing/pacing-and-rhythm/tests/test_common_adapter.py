from scripts.timeline_engine import normalize_timeline

def test_shared_timeline_is_accepted_by_pacing_adapter():
    result = normalize_timeline({"title":"Shared","duration":2,"frame_rate":24,"shots":[{"id":"a","start":0,"end":1},{"id":"b","start":1,"end":2}]})
    assert result["duration_seconds"] == 2
    assert result["shots"][1]["end_seconds"] == 2
