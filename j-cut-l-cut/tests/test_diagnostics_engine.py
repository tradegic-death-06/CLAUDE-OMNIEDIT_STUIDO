import unittest
from scripts.jl_engine import analyze_project

class DiagnosticTests(unittest.TestCase):
    def base(self):
        return {"title":"Dialogue","duration_seconds":4,"shots":[
            {"id":"A","start_seconds":0,"end_seconds":2},{"id":"B","start_seconds":2,"end_seconds":4}],
            "audio_segments":[
                {"id":"out","source_shot_id":"A","role":"dialogue","start_seconds":0,"end_seconds":2.4,"speaker_id":"a"},
                {"id":"in","source_shot_id":"B","role":"dialogue","start_seconds":1.7,"end_seconds":4,"speaker_id":"b"}]}
    def test_combined_dialogue_bridges_warn_about_intelligibility(self):
        r=analyze_project(self.base())
        codes={x["code"] for x in r["findings"]}
        self.assertIn("COMBINED_J_AND_L_BRIDGE",codes)
        self.assertIn("DIALOGUE_BRIDGE_INTELLIGIBILITY_REVIEW",codes)
    def test_insufficient_preroll_and_postroll(self):
        p=self.base();p["audio_segments"][0]["available_postroll_seconds"]=0.1;p["audio_segments"][1]["available_preroll_seconds"]=0.1
        codes={x["code"] for x in analyze_project(p)["findings"]}
        self.assertIn("INSUFFICIENT_J_CUT_HANDLE",codes);self.assertIn("INSUFFICIENT_L_CUT_HANDLE",codes)
    def test_long_bridge_review(self):
        p=self.base();p["audio_segments"][1]["start_seconds"]=0.5
        codes={x["code"] for x in analyze_project(p, {"long_bridge_review_seconds":1.0})["findings"]}
        self.assertIn("LONG_J_CUT_REVIEW",codes)
    def test_invalid_settings(self):
        with self.assertRaises(ValueError):analyze_project(self.base(),{"long_bridge_review_seconds":-1})
    def test_wrong_boolean_setting(self):
        with self.assertRaises(ValueError):analyze_project(self.base(),{"dialogue_overlap_review":"yes"})
if __name__=="__main__":unittest.main()
