import unittest
from scripts.timeline_engine import normalize_timeline
from scripts.music_engine import analyze_music

def timeline(cut_at=1.0):
    return normalize_timeline({"shots":[
        {"id":"a","start_seconds":0,"end_seconds":cut_at},
        {"id":"b","start_seconds":cut_at,"end_seconds":4}]})

class MusicTests(unittest.TestCase):
    def test_constant_grid_alignment(self):
        result=analyze_music(timeline(),{"bpm":120,"offset_seconds":0,"beats_per_bar":4})
        self.assertEqual(result["cuts"][0]["absolute_offset_ms"],0)
        self.assertEqual(result["cuts"][0]["beat_in_bar"],3)
    def test_tempo_map_selects_local_tempo(self):
        music={"tempo_map":[
            {"start_seconds":0,"end_seconds":2,"bpm":120,"offset_seconds":0},
            {"start_seconds":2,"end_seconds":4,"bpm":60,"offset_seconds":2}]}
        result=analyze_music(timeline(2.5),music)
        self.assertEqual(result["cuts"][0]["tempo_bpm"],60)
        self.assertEqual(result["tempo_transitions"][0]["change_bpm"],-60)
    def test_meter_map_changes_bar_grouping(self):\n        result=analyze_music(timeline(2.5),{"tempo_map":[{"start_seconds":0,"end_seconds":4,"bpm":60,"offset_seconds":0}],"meter_map":[{"start_seconds":0,"end_seconds":2,"beats_per_bar":4,"unit":4,"beat_anchor_seconds":0},{"start_seconds":2,"end_seconds":4,"beats_per_bar":3,"unit":4,"beat_anchor_seconds":2}]})\n        self.assertEqual(result["cuts"][0]["beats_per_bar"],3)\n        self.assertEqual(result["meter_map"][1]["unit"],4)\n    def test_subdivision_is_reported(self):
        result=analyze_music(timeline(0.25),{"bpm":120,"subdivision":2})
        self.assertEqual(result["cuts"][0]["subdivision_count"],2)
    def test_phrase_and_accent_context_is_reported(self):
        result=analyze_music(timeline(1.0),{"bpm":120,
            "phrases":[{"id":"p1","start_seconds":0,"end_seconds":1.1}],
            "accents":[{"time_seconds":1.0}]})
        self.assertEqual(result["cuts"][0]["nearest_phrase_id"],"p1")
        self.assertEqual(result["accent_count"],1)
    def test_invalid_bpm_and_overlapping_tempo_segments_rejected(self):
        with self.assertRaises(ValueError): analyze_music(timeline(),{"bpm":0})
        with self.assertRaises(ValueError): analyze_music(timeline(),{"tempo_map":[
            {"start_seconds":0,"end_seconds":3,"bpm":120},
            {"start_seconds":2,"end_seconds":4,"bpm":100}]})
    def test_invalid_subdivision_rejected(self):
        with self.assertRaises(ValueError): analyze_music(timeline(),{"bpm":120,"subdivision":5})

if __name__=="__main__": unittest.main()
