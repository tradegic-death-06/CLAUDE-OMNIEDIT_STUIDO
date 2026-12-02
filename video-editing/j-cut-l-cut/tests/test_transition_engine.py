import unittest
from scripts.transition_engine import validate_project,classify_transitions
def make(a_end=10,b_start=10):
 return {"picture_clips":[{"id":"A","start_seconds":0,"end_seconds":10},{"id":"B","start_seconds":10,"end_seconds":15}],"audio_segments":[{"id":"out","clip_id":"A","kind":"dialogue","track":"D1","start_seconds":0,"end_seconds":a_end},{"id":"in","clip_id":"B","kind":"dialogue","track":"D2","start_seconds":b_start,"end_seconds":15}]}
class Tests(unittest.TestCase):
 def test_j(self):
  t=classify_transitions(validate_project(make(b_start=9)))[0]; self.assertEqual(t["classification"],"j_cut"); self.assertEqual(t["incoming_audio_lead_seconds"],1)
 def test_l(self):
  t=classify_transitions(validate_project(make(a_end=11)))[0]; self.assertEqual(t["classification"],"l_cut"); self.assertEqual(t["outgoing_audio_tail_seconds"],1)
 def test_combined(self): self.assertEqual(classify_transitions(validate_project(make(11,9)))[0]["classification"],"combined_jl_cut")
 def test_straight(self): self.assertEqual(classify_transitions(validate_project(make()))[0]["classification"],"straight_cut")
 def test_segment_must_span_cut(self):
  p=make(b_start=9); p["audio_segments"][1]["end_seconds"]=9.8; self.assertEqual(classify_transitions(validate_project(p))[0]["classification"],"straight_cut")
 def test_gap_not_cut(self):
  p=make(); p["picture_clips"][1]["start_seconds"]=11; self.assertEqual(classify_transitions(validate_project(p))[0]["classification"],"no_picture_boundary")
 def test_duplicate_picture_id(self):
  p=make(); p["picture_clips"][1]["id"]="A"
  with self.assertRaises(ValueError): validate_project(p)
 def test_invalid_audio_reference(self):
  p=make(); p["audio_segments"][0]["clip_id"]="missing"
  with self.assertRaises(ValueError): validate_project(p)
 def test_nan_rejected(self):
  p=make(); p["picture_clips"][0]["end_seconds"]=float("nan")
  with self.assertRaises(ValueError): validate_project(p)
if __name__=="__main__": unittest.main()
