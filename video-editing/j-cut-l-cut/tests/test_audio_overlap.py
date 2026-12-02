import unittest
from scripts.audio_overlap_engine import analyze_audio_overlaps
from scripts.transition_engine import validate_project
from scripts.timeline_engine import inspect_timeline
class Tests(unittest.TestCase):
 def test_overlap_duration(self):
  a=[{"id":"a","start_seconds":0,"end_seconds":4,"kind":"dialogue","track":"DX"},{"id":"b","start_seconds":2,"end_seconds":5,"kind":"music","track":"MX"}]
  r=analyze_audio_overlaps(a); self.assertEqual(r["overlap_count"],1); self.assertEqual(r["overlaps"][0]["duration_seconds"],2)
 def test_touching_is_not_overlap(self):
  a=[{"id":"a","start_seconds":0,"end_seconds":2,"kind":"dialogue","track":"DX"},{"id":"b","start_seconds":2,"end_seconds":5,"kind":"music","track":"MX"}]
  self.assertEqual(analyze_audio_overlaps(a)["overlap_count"],0)
 def test_dialogue_overlap_flag(self):
  p={"picture_clips":[{"id":"A","start_seconds":0,"end_seconds":5}],"audio_segments":[{"id":"a","clip_id":"A","kind":"dialogue","track":"D1","start_seconds":0,"end_seconds":4},{"id":"b","clip_id":"A","kind":"dialogue","track":"D2","start_seconds":2,"end_seconds":5}]}
  codes=[f["code"] for f in inspect_timeline(validate_project(p))["findings"]]; self.assertIn("MULTI_DIALOGUE_OVERLAP",codes)
if __name__=="__main__": unittest.main()
