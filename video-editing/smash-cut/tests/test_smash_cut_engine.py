import json,unittest
from scripts.smash_cut_engine import analyze,validate,InputError,markdown_report
BASE={'project':'test','shots':[{'id':'a','start':0,'end':2,'mood':'calm','tone':'serious','emotion':'calm','sound_state':'silence','loudness_db':-50,'shot_scale':'wide','colour':'cool','narrative_function':'setup'},{'id':'b','start':2,'end':3,'mood':'chaotic','tone':'comic','emotion':'surprise','sound_state':'music','loudness_db':-10,'shot_scale':'close','colour':'warm','narrative_function':'reversal'}]}
class Tests(unittest.TestCase):
 def test_strong(self): self.assertEqual(analyze(BASE)['transitions'][0]['verdict'],'strong_candidate')
 def test_no_audio_required(self):
  d=json.loads(json.dumps(BASE))
  for s in d['shots']: s.pop('sound_state'); s.pop('loudness_db')
  self.assertGreater(analyze(d)['transitions'][0]['score'],0)
 def test_silence_sound(self): self.assertIn('silence_to_sound',analyze(BASE)['transitions'][0]['reasons'])
 def test_reverse_silence(self):
  d=json.loads(json.dumps(BASE)); d['shots'][0]['sound_state']='music'; d['shots'][1]['sound_state']='silence'
  self.assertIn('sound_to_silence',analyze(d)['transitions'][0]['reasons'])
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
 def test_bool_numeric(self):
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
 def test_negative_weights(self):
  with self.assertRaises(InputError): analyze(BASE,{'weights':{'audio':-1}})
 def test_zero_weights(self):
  with self.assertRaises(InputError): analyze(BASE,{'weights':{'audio':0}})
 def test_threshold(self):
  with self.assertRaises(InputError): analyze(BASE,{'smash_cut_threshold':101})
 def test_markdown(self): self.assertIn('Transition diagnostics',markdown_report(analyze(BASE)))
 def test_one_shot(self):
  with self.assertRaises(InputError): validate({'shots':[BASE['shots'][0]]})
 def test_numeric_string(self):
  d=json.loads(json.dumps(BASE)); d['shots'][0]['start']='0'
  with self.assertRaises(InputError): validate(d)
 def test_summary(self):
  r=analyze(BASE); self.assertEqual(sum(r['summary'][k] for k in ('strong_candidates','moderate_candidates','weak_candidates')),1)
 def test_confidence_reduction(self):
  d=json.loads(json.dumps(BASE)); d['shots'][0]['annotation_confidence']=.2
  self.assertLess(analyze(d)['transitions'][0]['confidence'],analyze(BASE)['transitions'][0]['confidence'])
if __name__=='__main__': unittest.main()
