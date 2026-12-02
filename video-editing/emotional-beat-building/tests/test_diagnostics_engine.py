import unittest
from scripts.diagnostics_engine import diagnose

class DiagnosticsTests(unittest.TestCase):
    def test_gap_reversal_and_counterpoint(self):
        beats = [
            {"id":"a","start_seconds":0,"end_seconds":1,"intensity":2,"performance":[]},
            {"id":"b","start_seconds":2,"end_seconds":3,"intensity":8,"performance":[],"audiovisual_relationship":"counterpoint"}
        ]
        transitions = [{"from_beat":"a","to_beat":"b","transition_type":"emotional_reversal_or_contrast",
                        "transition_rationale":"","emotions_leaving":["calm"],"emotions_entering":["anger"],
                        "intensity_delta":6}]
        findings = diagnose({}, beats, transitions, {"minimum_gap_review_seconds":0.5,"intensity_spike_delta":4,"short_transition_window_seconds":3})
        codes = {f["code"] for f in findings}
        self.assertIn("EMOTIONAL_GAP", codes)
        self.assertIn("UNEXPLAINED_EMOTIONAL_REVERSAL", codes)
        self.assertIn("INTENSITY_SPIKE", codes)
        self.assertIn("AUDIOVISUAL_COUNTERPOINT", codes)

if __name__ == "__main__": unittest.main()
