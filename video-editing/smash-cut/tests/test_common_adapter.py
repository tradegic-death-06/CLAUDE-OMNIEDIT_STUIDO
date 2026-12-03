from scripts.smash_cut_engine import analyze

def test_shared_timeline_is_accepted_by_smash_adapter():
    result = analyze({"title":"Shared","duration":2,"shots":[{"id":"a","start":0,"end":1},{"id":"b","start":1,"end":2}]})
    assert result["project"] == "Shared"
    assert result["shot_count"] == 2
