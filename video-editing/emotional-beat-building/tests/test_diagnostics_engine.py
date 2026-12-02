import unittest
from scripts.diagnostics_engine import diagnose

class DiagnosticsTests(unittest.TestCase):
    def test_gap_reversal_spike_counterpoint_and_coverage(self):
        beats=[{"id":"a","start_seconds":0,"end_seconds":1,"duration_seconds":1,"intensity":2,"emotions":["calm"],"performance":[]},
               {"id":"b","start_seconds":2,"end_seconds":3,"duration_seconds":1,"intensity":8,"emotions":["anger"],"performance":[],"audiovisual_relationship":"counterpoint"}]
        transitions=[{"from_beat":"a","to_beat":"b","transition_type":"emotional_reversal_or_contrast","transition_rationale":"",
                      "emotions_leaving":["calm"],"emotions_entering":["anger"],"intensity_delta":6,"profile_shift":None}]
        findings=diagnose({"duration_seconds":4},beats,transitions,{})
        codes={f["code"] for f in findings}
        for code in ("EMOTIONAL_GAP","UNEXPLAINED_EMOTIONAL_REVERSAL","INTENSITY_SPIKE","AUDIOVISUAL_COUNTERPOINT","LOW_ANNOTATION_COVERAGE"):
            self.assertIn(code,codes)
    def test_intended_release_checks_ending(self):
        beats=[{"id":"a","start_seconds":0,"end_seconds":2,"duration_seconds":2,"intensity":8,"emotions":["anger"],"performance":[]}]
        findings=diagnose({"duration_seconds":2,"intended_resolution":"release"},beats,[],{})
        self.assertIn("ENDING_WITHOUT_ANNOTATED_RELEASE",{f["code"] for f in findings})
    def test_flat_intensity_with_mood_changes(self):
        beats=[{"id":str(i),"start_seconds":i,"end_seconds":i+1,"duration_seconds":1,"intensity":4,"emotions":[e],"performance":[]} for i,e in enumerate(("anger","joy","sadness"))]
        findings=diagnose({"duration_seconds":3},beats,[],{})
        self.assertIn("FLAT_INTENSITY_WITH_MOOD_CHANGES",{f["code"] for f in findings})
    def test_rejects_invalid_settings(self):
        with self.assertRaises(ValueError): diagnose({"duration_seconds":1},[{"id":"a","start_seconds":0,"end_seconds":1,"duration_seconds":1,"intensity":2,"emotions":["calm"]}],[],{"minimum_annotation_coverage_ratio":2})

if __name__=="__main__": unittest.main()
