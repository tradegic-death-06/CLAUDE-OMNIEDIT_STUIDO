import json,unittest
from pathlib import Path
from scripts.smash_cut_engine import analyze,validate,validate_profile,load_profile,InputError,markdown_report,analyze_transition
BASE={'project':'test','shots':[{'id':'a','start':0,'end':2,'mood':'calm','tone':'serious','emotion':'calm','sound_state':'silence','loudness_db':-50,'shot_scale':'wide','colour':'cool','narrative_function':'setup','brightness':.2,'visual_density':.1},{'id':'b','start':2,'end':3,'mood':'chaotic','tone':'comic','emotion':'surprise','sound_state':'music','loudness_db':-10,'shot_scale':'close','colour':'warm','narrative_function':'reversal','brightness':.9,'visual_density':.8}]}
class EngineTests(unittest.TestCase):
 def test_strong(self): self.assertEqual(analyze(BASE)['transitions'][0]['verdict'],'strong_candidate')
 def test_audio_optional(self):
  d=json.loads(json.dumps(BASE)); [s.pop('sound_state') for s in d['shots']]; [s.pop('loudness_db') for s in d['shots']]; self.assertGreater(analyze(d)['transitions'][0]['score'],0)
 def test_silence_reasons(self): self.assertIn('silence_to_sound',analyze(BASE)['transitions'][0]['reasons'])
 def test_reverse_silence(self):
  d=json.loads(json.dumps(BASE)); d['shots'][0]['sound_state']='music'; d['shots'][1]['sound_state']='silence'; self.assertIn('sound_to_silence',analyze(d)['transitions'][0]['reasons'])
 def test_loudness_delta(self): self.assertEqual(analyze(BASE)['transitions'][0]['audio_loudness_delta_db'],40)
 def test_duplicate_ids(self):
  d=json.loads(json.dumps(BASE)); d['shots'][1]['id']='a'
  with self.assertRaises(InputError): validate(d)
 def test_overlap(self):
  d=json.loads(json.dumps(BASE)); d['shots'][1]['start']=1
  with self.assertRaises(InputError): validate(d)
 def test_zero_duration(self):
  d=json.loads(json.dumps(BASE)); d['shots'][0]['end']=0
  with self.assertRaises(InputError): validate(d)
 def test_boolean_numeric(self):
  d=json.loads(json.dumps(BASE)); d['shots'][0]['energy']=True
  with self.assertRaises(InputError): validate(d)
 def test_nan(self):
  d=json.loads(json.dumps(BASE)); d['shots'][0]['energy']=float('nan')
  with self.assertRaises(InputError): validate(d)
 def test_bad_emotion(self):
  d=json.loads(json.dumps(BASE)); d['shots'][0]['emotion']='ecstatic'
  with self.assertRaises(InputError): validate(d)
 def test_confidence_bounds(self):
  d=json.loads(json.dumps(BASE)); d['shots'][0]['annotation_confidence']=1.1
  with self.assertRaises(InputError): validate(d)
 def test_brightness_bounds(self):
  d=json.loads(json.dumps(BASE)); d['shots'][0]['brightness']=1.1
  with self.assertRaises(InputError): validate(d)
 def test_density_bounds(self):
  d=json.loads(json.dumps(BASE)); d['shots'][0]['visual_density']=-.1
  with self.assertRaises(InputError): validate(d)
 def test_profile_negative(self):
  with self.assertRaises(InputError): validate_profile({'weights':{k:(-1 if k=='audio' else 1) for k in ('tonal','audio','visual','pacing','emotion','narrative')}})
 def test_profile_unknown_weight(self):
  with self.assertRaises(InputError): validate_profile({'weights':{'other':1}})
 def test_threshold_bounds(self):
  with self.assertRaises(InputError): validate_profile({'smash_cut_threshold':101})
 def test_timing_offsets_validation(self):
  with self.assertRaises(InputError): validate_profile({'timing_offsets':[]})
 def test_brightness_contributes(self):
  a={'id':'a','start':0,'end':1,'brightness':0}; b={'id':'b','start':1,'end':2,'brightness':1}; self.assertGreater(analyze_transition(a,b)['components']['visual'],0)
 def test_density_contributes(self):
  a={'id':'a','start':0,'end':1,'visual_density':0}; b={'id':'b','start':1,'end':2,'visual_density':1}; self.assertGreater(analyze_transition(a,b)['components']['visual'],0)
 def test_timing_diagnostics(self):
  t=analyze(BASE)['transitions'][0]; self.assertTrue(t['timing_options']); self.assertIn('recommendation',t); self.assertIsInstance(t['diagnostics'],list)
 def test_summary(self):
  r=analyze(BASE); self.assertEqual(sum(r['summary'][k] for k in ('strong_candidates','moderate_candidates','weak_candidates','insufficient_annotation')),1)
 def test_markdown(self): self.assertIn('Transition diagnostics',markdown_report(analyze(BASE)))
 def test_one_shot(self):
  with self.assertRaises(InputError): validate({'shots':[BASE['shots'][0]]})
 def test_numeric_string(self):
  d=json.loads(json.dumps(BASE)); d['shots'][0]['start']='0'
  with self.assertRaises(InputError): validate(d)
 def test_confidence_override(self):
  d=json.loads(json.dumps(BASE)); [s.update(annotation_confidence=.1) for s in d['shots']]; self.assertEqual(analyze(d)['transitions'][0]['verdict'],'insufficient_annotation')
 def test_profile_file(self):
  p=load_profile(Path(__file__).parents[1]/'config/smash-cut-profiles.json','comedy'); self.assertEqual(p['name'],'comedy')
 def test_annotated_pause(self):
  d=json.loads(json.dumps(BASE)); d['shots'][1]['pause_before']=1.2; t=analyze(d)['transitions'][0]; self.assertIn('annotated_pause_before_incoming_shot',t['reasons']); self.assertEqual(t['pause_before_seconds'],1.2)
if __name__=='__main__': unittest.main()
