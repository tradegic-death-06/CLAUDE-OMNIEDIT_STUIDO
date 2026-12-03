import unittest
from scripts.timeline_engine import normalize_timeline
from scripts.tempo_engine import analyze_tempo

class TempoTests(unittest.TestCase):
    def test_section_density_and_transitions(self):
        timeline=normalize_timeline({"shots":[
            {"id":"a","start_seconds":0,"end_seconds":1},
            {"id":"b","start_seconds":1,"end_seconds":1.5},
            {"id":"c","start_seconds":1.5,"end_seconds":2},
            {"id":"d","start_seconds":2,"end_seconds":4}]})
        result=analyze_tempo(timeline,[{"id":"one","start_seconds":0,"end_seconds":2},
            {"id":"two","start_seconds":2,"end_seconds":4}])
        self.assertEqual(len(result["transitions"]),1)
        self.assertEqual(result["transitions"][0]["direction"],"decelerates")
    def test_invalid_window_and_section_rejected(self):
        timeline=normalize_timeline({"shots":[{"id":"a","start_seconds":0,"end_seconds":2}]})
        with self.assertRaises(ValueError): analyze_tempo(timeline,window_seconds=0)
        with self.assertRaises(ValueError): analyze_tempo(timeline,[{"start_seconds":2,"end_seconds":1}])

if __name__=="__main__": unittest.main()
