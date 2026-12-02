import unittest
from scripts.report_engine import analyze_project,render_markdown
class Tests(unittest.TestCase):
 def setUp(self):
  self.p={"title":"test","picture_clips":[{"id":"A","start_seconds":0,"end_seconds":5,"scene_id":"one"},{"id":"B","start_seconds":5,"end_seconds":10,"scene_id":"two"}],"audio_segments":[{"id":"a","clip_id":"A","kind":"dialogue","track":"D1","start_seconds":0,"end_seconds":7,"speaker_id":"A"},{"id":"b","clip_id":"B","kind":"dialogue","track":"D2","start_seconds":4,"end_seconds":10,"speaker_id":"B"}]}
 def test_findings(self):
  r=analyze_project(self.p,{"long_tail_review_seconds":1}); codes={f["code"] for f in r["findings"]}
  self.assertEqual(r["summary"]["combined_count"],1); self.assertIn("COMBINED_JL_CUT",codes); self.assertIn("SPEAKER_HANDOFF_OVERLAP",codes); self.assertIn("SCENE_CROSSING_AUDIO",codes)
 def test_markdown(self): self.assertIn("combined_jl_cut",render_markdown(analyze_project(self.p)))
 def test_invalid(self):
  with self.assertRaises(ValueError): analyze_project({"picture_clips":[]})
if __name__=="__main__": unittest.main()
