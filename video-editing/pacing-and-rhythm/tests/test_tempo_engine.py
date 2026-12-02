import unittest
from scripts.timeline_engine import normalize_timeline
from scripts.tempo_engine import analyze_tempo

class TempoTests(unittest.TestCase):
    def test_section_density_and_direction(self):
        shots=[{"id":"a","start_seconds":0,"end_seconds":4},{"id":"b","start_seconds":4,"end_seconds":5},{"id":"c","start_seconds":5,"end_seconds":6},{"id":"d","start_seconds":6,"end_seconds":7},{"id":"e","start_seconds":7,"end_seconds":8},{"id":"f","start_seconds":8,"end_seconds":10}]
        t=normalize_timeline({"shots":shots})
        result=analyze_tempo(t,[{"id":"slow","start_seconds":0,"end_seconds":5},{"id":"fast","start_seconds":5,"end_seconds":10}])
        self.assertEqual(result["transitions"][0]["direction"],"accelerates")
    def test_invalid_window_rejected(self):
        t=normalize_timeline({"shots":[{"id":"a","start_seconds":0,"end_seconds":1}]})
        with self.assertRaises(ValueError): analyze_tempo(t,window_seconds=0)

if __name__=="__main__": unittest.main()
