import json,unittest
from pathlib import Path
from scripts.match_engine import analyze_sequence,vec,jac,colours
from scripts.report_engine import render_markdown
R=Path(__file__).resolve().parents[1]
class ScoringTests(unittest.TestCase):
 def test_jaccard(self):self.assertAlmostEqual(jac(["a","b"],["b","c"]),1/3)
 def test_opposite_vectors(self):self.assertEqual(vec([1,0],[-1,0]),0)
 def test_colour_identical(self):self.assertEqual(colours(["#FFFFFF"],["#FFFFFF"]),1)
 def test_colour_invalid(self):
  with self.assertRaises(ValueError):colours(["red"],["#FFFFFF"])
 def test_markdown(self):
  s=json.loads((R/"templates/match-cut-analysis.json").read_text());c=json.loads((R/"config/match-cut-profiles.json").read_text());m=render_markdown(analyze_sequence(s,c));self.assertIn("SHOT_A -> SHOT_B",m);self.assertIn("Confidence",m)
 def test_bad_vector_shape(self):
  s={"title":"x","shots":[{"id":"a","features":{"motion_vector":[1]}},{"id":"b"}]};c={"profiles":{"balanced":{"weights":{"direction":1}}}}
  with self.assertRaises(ValueError):analyze_sequence(s,c)
