import unittest
from scripts.emotion_transition_engine import compare_beats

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

if __name__ == "__main__": unittest.main()
