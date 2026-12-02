import unittest
from scripts.timeline_engine import normalize_timeline, timeline_summary

class TimelineTests(unittest.TestCase):
    def test_shots_are_sorted_and_cuts_derived(self):
        result=normalize_timeline({"shots":[
            {"id":"b","start_seconds":1,"end_seconds":2},
            {"id":"a","start_seconds":0,"end_seconds":1}]})
        self.assertEqual([s["id"] for s in result["shots"]],["a","b"])
        self.assertEqual(result["cut_count"],1)
    def test_gap_and_overlap_are_reported(self):
        gap=normalize_timeline({"shots":[{"id":"a","start_seconds":0,"end_seconds":1},{"id":"b","start_seconds":2,"end_seconds":3}]})
        overlap=normalize_timeline({"shots":[{"id":"a","start_seconds":0,"end_seconds":2},{"id":"b","start_seconds":1,"end_seconds":3}]})
        self.assertEqual(gap["findings"][0]["code"],"TIMELINE_GAP")
        self.assertEqual(overlap["findings"][0]["code"],"SHOT_OVERLAP")
    def test_duplicate_ids_and_invalid_durations_rejected(self):
        with self.assertRaises(ValueError): normalize_timeline({"shots":[
            {"id":"a","start_seconds":0,"end_seconds":1},{"id":"a","start_seconds":1,"end_seconds":2}]})
        with self.assertRaises(ValueError): normalize_timeline({"shots":[{"id":"a","start_seconds":1,"end_seconds":1}]})
    def test_non_finite_times_rejected(self):
        with self.assertRaises(ValueError): normalize_timeline({"shots":[{"id":"a","start_seconds":0,"end_seconds":float("nan")}]})
    def test_summary_uses_shot_durations_not_gaps(self):
        result=normalize_timeline({"shots":[{"id":"a","start_seconds":0,"end_seconds":2},{"id":"b","start_seconds":4,"end_seconds":6}]})
        self.assertEqual(timeline_summary(result)["mean_shot_duration_seconds"],2)

if __name__=="__main__": unittest.main()
