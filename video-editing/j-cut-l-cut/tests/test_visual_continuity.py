import unittest
from scripts.transition_engine import validate_project,classify_transitions
from scripts.visual_continuity_engine import analyze_visual_continuity
from scripts.scene_boundary_engine import analyze_scene_bridges
class Tests(unittest.TestCase):
 def test_scene_bridge(self):
  p={"picture_clips":[{"id":"A","start_seconds":0,"end_seconds":5,"scene_id":"one"},{"id":"B","start_seconds":5,"end_seconds":10,"scene_id":"two"}],"audio_segments":[{"id":"bridge","clip_id":"A","kind":"music","track":"MX","start_seconds":0,"end_seconds":7}]}
  t=validate_project(p); x=classify_transitions(t)
  self.assertTrue(analyze_visual_continuity(t,x)["boundaries"][0]["scene_change"]); self.assertEqual(analyze_scene_bridges(t,x)["bridge_count"],1)
 def test_same_scene(self):
  p={"picture_clips":[{"id":"A","start_seconds":0,"end_seconds":5,"scene_id":"one"},{"id":"B","start_seconds":5,"end_seconds":10,"scene_id":"one"}],"audio_segments":[]}
  t=validate_project(p); self.assertFalse(analyze_visual_continuity(t,classify_transitions(t))["boundaries"][0]["scene_change"])
if __name__=="__main__": unittest.main()
