import unittest
from scripts.timeline_engine import normalize_project

class TimelineTests(unittest.TestCase):
    def base(self):
        return {"title":"T","duration_seconds":4,"shots":[
            {"id":"A","start_seconds":0,"end_seconds":2},
            {"id":"B","start_seconds":2,"end_seconds":4}],"audio_segments":[]}
    def test_rejects_bad_scene_metadata(self):
        p=self.base();p["shots"][0]["scene_id"]=[]
        with self.assertRaises(ValueError):normalize_project(p)
    def test_rejects_non_string_context(self):
        p=self.base();p["context"]={}
        with self.assertRaises(ValueError):normalize_project(p)
    def test_valid_project(self):
        self.assertEqual(len(normalize_project(self.base())["shots"]),2)
    def test_requires_two_shots(self):
        p=self.base();p["shots"]=p["shots"][:1]
        with self.assertRaises(ValueError):normalize_project(p)
    def test_rejects_overlapping_picture_clips(self):
        p=self.base();p["shots"][1]["start_seconds"]=1.5
        with self.assertRaises(ValueError):normalize_project(p)
    def test_rejects_duplicate_shot_ids(self):
        p=self.base();p["shots"][1]["id"]="A"
        with self.assertRaises(ValueError):normalize_project(p)
    def test_rejects_nan_duration(self):
        p=self.base();p["duration_seconds"]=float("nan")
        with self.assertRaises(ValueError):normalize_project(p)
    def test_rejects_unknown_audio_source(self):
        p=self.base();p["audio_segments"]=[{"id":"x","source_shot_id":"X","start_seconds":0,"end_seconds":1}]
        with self.assertRaises(ValueError):normalize_project(p)
    def test_rejects_invalid_audio_role(self):
        p=self.base();p["audio_segments"]=[{"id":"x","role":"wrong","start_seconds":0,"end_seconds":1}]
        with self.assertRaises(ValueError):normalize_project(p)
    def test_rejects_audio_outside_sequence(self):
        p=self.base();p["audio_segments"]=[{"id":"x","start_seconds":0,"end_seconds":5}]
        with self.assertRaises(ValueError):normalize_project(p)
    def test_rejects_fade_longer_than_clip(self):
        p=self.base();p["audio_segments"]=[{"id":"x","start_seconds":0,"end_seconds":1,"fade_in_seconds":2}]
        with self.assertRaises(ValueError):normalize_project(p)
if __name__=="__main__":unittest.main()
