import unittest
from scripts.timeline_engine import normalize_timeline, timeline_summary

class TimelineTests(unittest.TestCase):
    def test_normalizes_and_counts_cuts(self):
        data=normalize_timeline({"shots":[{"id":"b","start_seconds":2,"end_seconds":4},{"id":"a","start_seconds":0,"end_seconds":2}]})
        self.assertEqual([s["id"] for s in data["shots"]],["a","b"])
        self.assertEqual(data["cut_count"],1)
        self.assertEqual(timeline_summary(data)["cuts_per_minute"],15.0)
    def test_mean_shot_duration_uses_shot_durations_not_sequence_span(self):
        data=normalize_timeline({"shots":[{"id":"a","start_seconds":0,"end_seconds":1},{"id":"b","start_seconds":2,"end_seconds":5}]})
        self.assertEqual(timeline_summary(data)["mean_shot_duration_seconds"],2.0)
    def test_reports_gap_and_overlap(self):
        data=normalize_timeline({"shots":[{"id":"a","start_seconds":0,"end_seconds":2},{"id":"b","start_seconds":3,"end_seconds":4}]})
        self.assertEqual(data["findings"][0]["code"],"TIMELINE_GAP")
        data=normalize_timeline({"shots":[{"id":"a","start_seconds":0,"end_seconds":2},{"id":"b","start_seconds":1.5,"end_seconds":3}]})
        self.assertEqual(data["findings"][0]["code"],"SHOT_OVERLAP")
    def test_rejects_duplicate_invalid_and_nonfinite(self):
        with self.assertRaises(ValueError): normalize_timeline({"shots":[{"id":"x","start_seconds":0,"end_seconds":1},{"id":"x","start_seconds":1,"end_seconds":2}]})
        with self.assertRaises(ValueError): normalize_timeline({"shots":[{"id":"x","start_seconds":2,"end_seconds":1}]})
        with self.assertRaises(ValueError): normalize_timeline({"shots":[{"id":"x","start_seconds":0,"end_seconds":float("inf")}]})

if __name__=="__main__": unittest.main()
