import unittest
from scripts.transition_timing_engine import compare_candidate_offsets
class Tests(unittest.TestCase):
 def test_candidate_delta(self):
  t=[{"from_clip":"A","to_clip":"B","classification":"combined_jl_cut","incoming_audio_lead_seconds":1.0,"outgoing_audio_tail_seconds":0.5}]
  r=compare_candidate_offsets(t,[{"from_clip":"A","to_clip":"B","lead_seconds":0.4,"tail_seconds":0.8}])[0]
  self.assertEqual(r["lead_delta_seconds"],-0.6); self.assertEqual(r["tail_delta_seconds"],0.3)
 def test_missing_boundary(self):
  r=compare_candidate_offsets([],[{"from_clip":"A","to_clip":"B","lead_seconds":0,"tail_seconds":0}])[0]; self.assertFalse(r["valid_boundary"])
if __name__=="__main__": unittest.main()
