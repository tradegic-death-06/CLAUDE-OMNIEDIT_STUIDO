import unittest
from scripts.timeline_engine import normalize_timeline
from scripts.rhythm_engine import analyze_rhythm

class RhythmTests(unittest.TestCase):
    def test_regular_intervals_are_described(self):
        t=normalize_timeline({"shots":[{"id":str(i),"start_seconds":i*2,"end_seconds":(i+1)*2} for i in range(5)]})
        result=analyze_rhythm(t)
        self.assertEqual(result["pattern"],"regular")
        self.assertEqual(result["interval_count"],3)
    def test_insufficient_data_is_explicit(self):
        t=normalize_timeline({"shots":[{"id":"a","start_seconds":0,"end_seconds":1},{"id":"b","start_seconds":1,"end_seconds":2}]})
        self.assertEqual(analyze_rhythm(t)["pattern"],"insufficient_data")

if __name__=="__main__": unittest.main()
