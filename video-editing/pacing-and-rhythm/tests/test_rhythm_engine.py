import unittest
from scripts.timeline_engine import normalize_timeline
from scripts.rhythm_engine import analyze_rhythm

def timeline(durations):
    shots=[]; cursor=0.0
    for i,duration in enumerate(durations):
        shots.append({"id":str(i),"start_seconds":cursor,"end_seconds":cursor+duration})
        cursor+=duration
    return normalize_timeline({"shots":shots})

class RhythmTests(unittest.TestCase):
    def test_regular_intervals_are_described(self):
        result=analyze_rhythm(timeline([2,2,2,2,2]))
        self.assertEqual(result["pattern"],"regular")
        self.assertEqual(result["interval_count"],3)
    def test_insufficient_data_is_explicit(self):
        self.assertEqual(analyze_rhythm(timeline([1,1]))["pattern"],"insufficient_data")
    def test_alternation_is_detected_as_a_review_prompt(self):
        result=analyze_rhythm(timeline([0.2,1,3,1,3,1,0.2]))
        self.assertTrue(result["alternation"]["possible_alternation"])
    def test_clusters_are_reported(self):
        result=analyze_rhythm(timeline([0.2,4,0.5,0.5,0.5,4,0.2]))
        self.assertGreaterEqual(result["cluster_count"],1)
    def test_no_universal_quality_score_is_emitted(self):
        result=analyze_rhythm(timeline([1,2,1,2,1]))
        self.assertNotIn("quality_score",result)

if __name__=="__main__": unittest.main()
