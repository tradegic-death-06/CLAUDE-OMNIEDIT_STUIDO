import unittest
from scripts.emotion_transition_engine import compare_beats
from scripts.emotional_engine import analyze_project

class TransitionTests(unittest.TestCase):
    def beat(self, ident, emotion, intensity):
        return {"id":ident,"emotions":[emotion],"intensity":intensity,
                "start_seconds":0 if ident=="a" else 2,"end_seconds":2 if ident=="a" else 4}
    def test_continuation(self):
        self.assertEqual(compare_beats(self.beat("a","joy",4),self.beat("b","joy",5))["transition_type"],"continuation")
    def test_same_emotion_escalation_is_not_flat_continuity(self):
        self.assertEqual(compare_beats(self.beat("a","anger",2),self.beat("b","anger",8))["transition_type"],"continuity_with_escalation")
    def test_sharp_escalation(self):
        self.assertEqual(compare_beats(self.beat("a","calm",2),self.beat("b","anger",8))["transition_type"],"sharp_escalation")
    def test_mixed_state_shift(self):
        result=compare_beats({"id":"a","emotions":["fear","anger"],"intensity":5,"start_seconds":0,"end_seconds":2},
                             {"id":"b","emotions":["fear","relief"],"intensity":5,"start_seconds":2,"end_seconds":4})
        self.assertEqual(result["transition_type"],"mixed_state_shift")
        self.assertEqual(result["shared_emotions"],["fear"])
    def test_profile_shift(self):
        project={"title":"Profile test","duration_seconds":2,"beats":[
            {"id":"a","start_seconds":0,"end_seconds":1,"emotions":["calm"],"intensity":2},
            {"id":"b","start_seconds":1,"end_seconds":2,"emotions":["anger"],"intensity":6}]}
        profiles={"calm":{"valence":0.2,"arousal":-0.5},"anger":{"valence":-0.8,"arousal":0.9}}
        report=analyze_project(project,profiles)
        self.assertEqual(report["transitions"][0]["profile_shift"]["valence_delta"],-1.0)
        self.assertEqual(report["transitions"][0]["profile_shift"]["arousal_delta"],1.4)
    def test_invalid_profile_rejected(self):
        project={"title":"T","duration_seconds":1,"beats":[{"id":"a","start_seconds":0,"end_seconds":1,"emotions":["calm"],"intensity":2}]}
        with self.assertRaises(ValueError): analyze_project(project,{"calm":{"valence":2,"arousal":0}})

if __name__=="__main__": unittest.main()
