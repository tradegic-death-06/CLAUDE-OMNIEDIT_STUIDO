import unittest
from scripts.emotion_transition_engine import compare_beats
from scripts.emotional_engine import analyze_project

class TransitionTests(unittest.TestCase):
    def beat(self, ident, emotion, intensity):
        return {"id": ident, "emotions": [emotion], "intensity": intensity,
                "start_seconds": 0 if ident == "a" else 2, "end_seconds": 2 if ident == "a" else 4}

    def test_continuation(self):
        self.assertEqual(compare_beats(self.beat("a", "joy", 4), self.beat("b", "joy", 5))["transition_type"], "continuation")

    def test_sharp_escalation(self):
        self.assertEqual(compare_beats(self.beat("a", "calm", 2), self.beat("b", "anger", 8))["transition_type"], "sharp_escalation")

    def test_mixed_state_shift(self):
        result = compare_beats({"id":"a","emotions":["fear","anger"],"intensity":5,"start_seconds":0,"end_seconds":2},
                               {"id":"b","emotions":["fear","relief"],"intensity":5,"start_seconds":2,"end_seconds":4})
        self.assertEqual(result["transition_type"], "mixed_state_shift")
        self.assertEqual(result["shared_emotions"], ["fear"])

    def test_project_profiles_are_used(self):
        project = {"title":"Profile test","duration_seconds":2,"emotion_profiles":{
            "calm":{"valence":0.2,"arousal":-0.5},
            "anger":{"valence":-0.8,"arousal":0.9}},
            "beats":[
                {"id":"a","start_seconds":0,"end_seconds":1,"emotions":["calm"],"intensity":2},
                {"id":"b","start_seconds":1,"end_seconds":2,"emotions":["anger"],"intensity":6}]}
        report = analyze_project(project)
        self.assertEqual(report["transitions"][0]["profile_shift"]["valence_delta"], -1.0)
        self.assertEqual(report["transitions"][0]["profile_shift"]["arousal_delta"], 1.4)

if __name__ == "__main__": unittest.main()
