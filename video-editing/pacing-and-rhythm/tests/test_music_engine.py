import unittest
from scripts.timeline_engine import normalize_timeline
from scripts.music_engine import analyze_music

class MusicTests(unittest.TestCase):
    def test_beat_grid_alignment(self):
        t=normalize_timeline({"shots":[{"id":"a","start_seconds":0,"end_seconds":1.0},{"id":"b","start_seconds":1.0,"end_seconds":2.5}]})
        result=analyze_music(t,{"bpm":120,"offset_seconds":0,"beats_per_bar":4,"alignment_tolerance_ms":1})
        self.assertEqual(result["cuts"][0]["absolute_offset_ms"],0)
        self.assertEqual(result["cuts"][0]["beat_in_bar"],3)
    def test_invalid_bpm_rejected(self):
        t=normalize_timeline({"shots":[{"id":"a","start_seconds":0,"end_seconds":1}]})
        with self.assertRaises(ValueError): analyze_music(t,{"bpm":0})

if __name__=="__main__": unittest.main()
