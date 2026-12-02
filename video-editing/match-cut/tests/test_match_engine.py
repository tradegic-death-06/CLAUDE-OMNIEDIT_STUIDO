import json,unittest
from pathlib import Path
from scripts.match_engine import analyze_sequence
R=Path(__file__).resolve().parents[1]
class EngineTests(unittest.TestCase):
 def setUp(self):self.s=json.loads((R/"templates/match-cut-analysis.json").read_text());self.c=json.loads((R/"config/match-cut-profiles.json").read_text())
 def test_adjacent_count(self):self.assertEqual(analyze_sequence(self.s,self.c)["candidate_count"],2)
 def test_graphic_overlap(self):self.assertEqual(analyze_sequence(self.s,self.c)["candidates"][0]["dimensions"]["graphic"]["score"],1)
 def test_missing_is_unknown(self):self.assertEqual(analyze_sequence(self.s,self.c)["candidates"][1]["dimensions"]["audio"]["status"],"unknown")
 def test_contrast_flag(self):self.assertIn("INTENTIONAL_CONTRAST",[x["code"] for x in analyze_sequence(self.s,self.c)["candidates"][1]["diagnostics"]])
 def test_duplicate_id(self):
  with self.assertRaises(ValueError):analyze_sequence({"title":"x","shots":[{"id":"a"},{"id":"a"}]},self.c)
 def test_bad_profile(self):
  with self.assertRaises(ValueError):analyze_sequence(self.s,self.c,"bad")
 def test_time_order(self):
  with self.assertRaises(ValueError):analyze_sequence({"title":"x","shots":[{"id":"a","time_seconds":3},{"id":"b","time_seconds":1}]},self.c)
 def test_sparse_confidence(self):
  r=analyze_sequence({"title":"x","shots":[{"id":"a"},{"id":"b"}]},self.c)["candidates"][0];self.assertEqual(r["confidence"],0)
