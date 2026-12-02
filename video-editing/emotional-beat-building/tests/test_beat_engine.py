import unittest
from scripts.beat_engine import normalize_beats

class BeatEngineTests(unittest.TestCase):
    def project(self):
        return {"title":"T","duration_seconds":4,"beats":[
            {"id":"a","start_seconds":0,"end_seconds":2,"emotions":["Calm"],"intensity":2},
            {"id":"b","start_seconds":2,"end_seconds":4,"emotions":["joy"],"intensity":7}]}
    def test_normalizes_and_preserves_order(self):
        beats=normalize_beats(self.project())
        self.assertEqual([b["id"] for b in beats],["a","b"])
        self.assertEqual(beats[0]["duration_seconds"],2.0)
        self.assertEqual(beats[0]["emotions"],["calm"])
    def test_rejects_overlap(self):
        p=self.project(); p["beats"][1]["start_seconds"]=1
        with self.assertRaises(ValueError): normalize_beats(p)
    def test_rejects_duplicate_ids(self):
        p=self.project(); p["beats"][1]["id"]="a"
        with self.assertRaises(ValueError): normalize_beats(p)
    def test_rejects_case_insensitive_duplicate_emotions(self):
        p=self.project(); p["beats"][0]["emotions"]=["Joy","joy"]
        with self.assertRaises(ValueError): normalize_beats(p)
    def test_rejects_out_of_range_intensity(self):
        p=self.project(); p["beats"][0]["intensity"]=11
        with self.assertRaises(ValueError): normalize_beats(p)
    def test_rejects_non_finite_values(self):
        for value in (float("nan"),float("inf"),float("-inf")):
            p=self.project(); p["duration_seconds"]=value
            with self.subTest(value=value), self.assertRaises(ValueError): normalize_beats(p)
    def test_rejects_performance_marker_outside_beat(self):
        p=self.project(); p["beats"][0]["performance"]=[{"time_seconds":1.5,"duration_seconds":1,"type":"pause"}]
        with self.assertRaises(ValueError): normalize_beats(p)
    def test_allows_gap(self):
        p=self.project(); p["beats"][1]["start_seconds"]=3
        self.assertEqual(len(normalize_beats(p)),2)

if __name__=="__main__": unittest.main()
