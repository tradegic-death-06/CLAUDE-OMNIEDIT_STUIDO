import unittest
from scripts.transition_engine import validate_project,classify_transitions
from scripts.dialogue_continuity_engine import analyze_dialogue
class Tests(unittest.TestCase):
 def test_handoff(self):
  p={"picture_clips":[{"id":"A","start_seconds":0,"end_seconds":5},{"id":"B","start_seconds":5,"end_seconds":10}],"audio_segments":[{"id":"a","clip_id":"A","kind":"dialogue","track":"D1","start_seconds":0,"end_seconds":6,"speaker_id":"A"},{"id":"b","clip_id":"B","kind":"dialogue","track":"D2","start_seconds":4,"end_seconds":10,"speaker_id":"B"}]}
  t=validate_project(p); r=analyze_dialogue(classify_transitions(t),t["audio_segments"])["boundaries"][0]
  self.assertTrue(r["dialogue_handoff_overlap"]); self.assertEqual(r["outgoing_speakers"],["A"]); self.assertEqual(r["incoming_speakers"],["B"])
 def test_ambience_not_dialogue(self):
  p={"picture_clips":[{"id":"A","start_seconds":0,"end_seconds":5},{"id":"B","start_seconds":5,"end_seconds":10}],"audio_segments":[{"id":"amb","clip_id":"B","kind":"ambience","track":"AMB","start_seconds":4,"end_seconds":10}]}
  t=validate_project(p); self.assertEqual(analyze_dialogue(classify_transitions(t),t["audio_segments"])["dialogue_segment_count"],0)
if __name__=="__main__": unittest.main()
