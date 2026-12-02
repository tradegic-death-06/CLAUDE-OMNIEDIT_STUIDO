import unittest
from scripts.beat_engine import normalize_beats, normalize_sections
class BeatEngineTests(unittest.TestCase):
 def project(self):return {"title":"T","duration_seconds":4,"beats":[{"id":"a","start_seconds":0,"end_seconds":2,"emotions":["Calm"],"intensity":2},{"id":"b","start_seconds":2,"end_seconds":4,"emotions":["joy"],"intensity":7}]}
 def test_normalizes_and_preserves_order(self):
  b=normalize_beats(self.project());self.assertEqual([x["id"] for x in b],["a","b"]);self.assertEqual(b[0]["duration_seconds"],2.0);self.assertEqual(b[0]["emotions"],["calm"])
 def test_rejects_overlap(self):
  p=self.project();p["beats"][1]["start_seconds"]=1
  with self.assertRaises(ValueError):normalize_beats(p)
 def test_rejects_duplicate_ids(self):
  p=self.project();p["beats"][1]["id"]="a"
  with self.assertRaises(ValueError):normalize_beats(p)
 def test_rejects_case_insensitive_duplicate_emotions(self):
  p=self.project();p["beats"][0]["emotions"]=["Joy","joy"]
  with self.assertRaises(ValueError):normalize_beats(p)
 def test_rejects_out_of_range_intensity(self):
  p=self.project();p["beats"][0]["intensity"]=11
  with self.assertRaises(ValueError):normalize_beats(p)
 def test_rejects_non_finite_values(self):
  for v in (float("nan"),float("inf"),float("-inf")):
   p=self.project();p["duration_seconds"]=v
   with self.subTest(value=v),self.assertRaises(ValueError):normalize_beats(p)
 def test_rejects_performance_marker_outside_beat(self):
  p=self.project();p["beats"][0]["performance"]=[{"time_seconds":1.5,"duration_seconds":1,"type":"pause"}]
  with self.assertRaises(ValueError):normalize_beats(p)
 def test_allows_gap(self):
  p=self.project();p["beats"][1]["start_seconds"]=3;self.assertEqual(len(normalize_beats(p)),2)
 def test_validates_sections_and_maps_beats(self):
  p=self.project();p["sections"]=[{"id":"act1","start_seconds":0,"end_seconds":2,"purpose":"setup"}]
  from scripts.emotional_engine import analyze_project
  self.assertEqual(analyze_project(p)["sections"][0]["beat_ids"],["a"])
 def test_rejects_overlapping_sections(self):
  p=self.project();p["sections"]=[{"id":"a","start_seconds":0,"end_seconds":3},{"id":"b","start_seconds":2,"end_seconds":4}]
  with self.assertRaises(ValueError):normalize_sections(p)
 def test_rejects_invalid_resolution(self):
  p=self.project();p["intended_resolution"]=[]
  with self.assertRaises(ValueError):normalize_beats(p)
if __name__=="__main__":unittest.main()
