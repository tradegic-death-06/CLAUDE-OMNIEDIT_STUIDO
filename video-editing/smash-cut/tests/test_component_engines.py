import unittest
from scripts.audio_impact_engine import analyze_audio_impact
from scripts.visual_discontinuity_engine import analyze_visual_discontinuity
from scripts.pacing_disruption_engine import analyze_pacing
from scripts.emotional_impact_engine import analyze_emotional_impact
from scripts.narrative_context_engine import analyze_narrative_context
from scripts.silence_engine import classify_silence_transition
from scripts.scoring_engine import weighted_score
from scripts.timing_engine import cut_timing_options
class ComponentTests(unittest.TestCase):
 def test_audio(self): self.assertGreater(analyze_audio_impact({'loudness_db':-40},{'loudness_db':-10})['score'],.9)
 def test_visual_legacy_shape(self): self.assertEqual(analyze_visual_discontinuity({'colour':'blue'},{'colour':'red'})[1],['colour'])
 def test_visual_brightness(self): self.assertGreater(analyze_visual_discontinuity({'brightness':0},{'brightness':1})[0],0)
 def test_pacing(self): self.assertGreater(analyze_pacing({'start':0,'end':4},{'start':4,'end':5})['score'],.7)
 def test_rhythm(self): self.assertGreater(analyze_pacing({'start':0,'end':1,'rhythm_rate':1},{'start':1,'end':2,'rhythm_rate':4})['rhythm_contrast'],0)
 def test_emotion(self): self.assertTrue(analyze_emotional_impact({'emotion':'calm'},{'emotion':'anger'})['changed'])
 def test_intended_impact(self): self.assertTrue(analyze_emotional_impact({'intended_impact':'comic'},{'intended_impact':'fear'})['intended_impact_changed'])
 def test_narrative(self): self.assertTrue(analyze_narrative_context({'narrative_function':'setup'},{'narrative_function':'payoff'})['changed'])
 def test_silence(self): self.assertEqual(classify_silence_transition({'sound_state':'silence'},{'sound_state':'music'}),'silence_to_sound')
 def test_weighted(self): self.assertEqual(weighted_score({'x':1},{'x':1}),100)
 def test_bad_weights(self):
  with self.assertRaises(ValueError): weighted_score({}, {'x':0})
 def test_bad_component(self):
  with self.assertRaises(ValueError): weighted_score({'x':2},{'x':1})
 def test_timing(self): self.assertIn({'offset_seconds':0.0,'cut_time':5.0},cut_timing_options({'start':0,'end':5}))
 def test_timing_clamped(self): self.assertTrue(all(0<=x['cut_time']<=5 for x in cut_timing_options({'start':0,'end':5},(-8,-1,0,1))))
if __name__=='__main__': unittest.main()
