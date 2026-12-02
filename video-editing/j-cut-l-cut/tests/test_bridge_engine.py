import unittest
from scripts.timeline_engine import normalize_project
from scripts.bridge_engine import analyze_bridges

class BridgeTests(unittest.TestCase):
    def project(self):
        return {"title":"T","duration_seconds":4,"frame_rate":24,
            "shots":[{"id":"A","start_seconds":0,"end_seconds":2},{"id":"B","start_seconds":2,"end_seconds":4}],
            "audio_segments":[]}
    def test_j_cut(self):
        p=self.project();p["audio_segments"]=[{"id":"b","source_shot_id":"B","role":"dialogue","start_seconds":1.5,"end_seconds":3}]
        r=analyze_bridges(normalize_project(p))[0]
        self.assertEqual(r["classification"],"J");self.assertEqual(r["j_cuts"][0]["lead"]["duration_frames"],12)
    def test_l_cut(self):
        p=self.project();p["audio_segments"]=[{"id":"a","source_shot_id":"A","role":"dialogue","start_seconds":0.5,"end_seconds":2.5}]
        r=analyze_bridges(normalize_project(p))[0]
        self.assertEqual(r["classification"],"L");self.assertEqual(r["l_cuts"][0]["lag"]["duration_seconds"],0.5)
    def test_combined_j_and_l(self):
        p=self.project();p["audio_segments"]=[
            {"id":"a","source_shot_id":"A","role":"dialogue","start_seconds":0.5,"end_seconds":2.4},
            {"id":"b","source_shot_id":"B","role":"dialogue","start_seconds":1.7,"end_seconds":3.5}]
        r=analyze_bridges(normalize_project(p))[0]
        self.assertEqual(r["classification"],"J+L")
    def test_synchronous_audio_is_not_split_edit(self):
        p=self.project();p["audio_segments"]=[
            {"id":"a","source_shot_id":"A","start_seconds":0,"end_seconds":2},
            {"id":"b","source_shot_id":"B","start_seconds":2,"end_seconds":4}]
        self.assertEqual(analyze_bridges(normalize_project(p))[0]["classification"],"NONE")
    def test_unattributed_music_is_not_called_j_or_l(self):
        p=self.project();p["audio_segments"]=[{"id":"music","role":"music","start_seconds":0,"end_seconds":4}]
        r=analyze_bridges(normalize_project(p))[0]
        self.assertEqual(r["classification"],"NONE");self.assertEqual(len(r["other_audio_bridges"]),1)
    def test_non_contiguous_picture_boundary_skips_classification(self):
        p=self.project();p["shots"][1]["start_seconds"]=2.2
        p["audio_segments"]=[{"id":"b","source_shot_id":"B","start_seconds":1.5,"end_seconds":3}]
        r=analyze_bridges(normalize_project(p))[0]
        self.assertFalse(r["picture_boundary_is_contiguous"]);self.assertEqual(r["classification"],"NONE")
    def test_prelap_ending_at_cut_is_not_j_cut(self):
        p=self.project();p["audio_segments"]=[{"id":"b","source_shot_id":"B","start_seconds":1.5,"end_seconds":2}]
        r=analyze_bridges(normalize_project(p))[0]
        self.assertEqual(r["classification"],"NONE");self.assertEqual(r["incoming_audio_prelap_not_crossing_cut"],["b"])
    def test_scene_level_source_classifies_only_when_scene_boundary_is_distinct(self):
        p=self.project()
        p["shots"][0]["scene_id"]="scene_a";p["shots"][1]["scene_id"]="scene_b"
        p["audio_segments"]=[{"id":"incoming","source_scene_id":"scene_b","role":"ambience","start_seconds":1.6,"end_seconds":3.0}]
        self.assertEqual(analyze_bridges(normalize_project(p))[0]["classification"],"J")
        p["shots"][1]["scene_id"]="scene_a"
        p["audio_segments"][0]["source_scene_id"]="scene_a"
        self.assertEqual(analyze_bridges(normalize_project(p))[0]["classification"],"NONE")
    def test_rejects_both_shot_and_scene_provenance(self):
        p=self.project();p["shots"][0]["scene_id"]="scene_a";p["shots"][1]["scene_id"]="scene_b"
        p["audio_segments"]=[{"id":"x","source_shot_id":"B","source_scene_id":"scene_b","start_seconds":1,"end_seconds":3}]
        with self.assertRaises(ValueError):normalize_project(p)
    def test_postlap_handle_sufficiency(self):
        p=self.project();p["audio_segments"]=[{"id":"a","source_shot_id":"A","start_seconds":1,"end_seconds":2.5,"available_postroll_seconds":0.2}]
        r=analyze_bridges(normalize_project(p))[0]
        self.assertFalse(r["l_cuts"][0]["handle_sufficient"])
if __name__=="__main__":unittest.main()
