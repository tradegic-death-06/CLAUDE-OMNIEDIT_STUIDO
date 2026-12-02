import unittest
from scripts.emotional_engine import analyze_project
from scripts.report_engine import render_markdown
class ReportTests(unittest.TestCase):
 def project(self):
  return {"title":"Test","duration_seconds":4,"sections":[{"id":"act1","start_seconds":0,"end_seconds":2,"purpose":"setup"}],"beats":[
   {"id":"a","start_seconds":0,"end_seconds":2,"emotions":["calm"],"intensity":2},
   {"id":"b","start_seconds":2,"end_seconds":4,"emotions":["joy"],"intensity":7,"transition_rationale":"A positive reveal"}]}
 def test_complete_pipeline(self):
  report=analyze_project(self.project());markdown=render_markdown(report)
  assert report["beat_count"]==2
  assert report["report_version"]=="1.1"
  assert "Annotation coverage" in markdown
  assert "Sequence sections" in markdown
  assert "recommendations" in report
 def test_mixed_emotions_are_preserved(self):
  p=self.project();p["beats"][0]["emotions"]=["fear","hope"]
  self.assertEqual(analyze_project(p)["beats"][0]["emotions"],["fear","hope"])
 def test_invalid_project_fails_clearly(self):
  p=self.project();p["beats"][0]["intensity"]=-1
  with self.assertRaises(ValueError):analyze_project(p)
if __name__=="__main__":unittest.main()
