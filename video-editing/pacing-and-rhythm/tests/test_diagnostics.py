import unittest
from scripts.report_engine import analyze_project, render_markdown

class DiagnosticsTests(unittest.TestCase):
    def project(self):
        return {"title":"Test","music":{"bpm":120},"shots":[
            {"id":"a","start_seconds":0,"end_seconds":0.2},
            {"id":"b","start_seconds":0.2,"end_seconds":0.4},
            {"id":"c","start_seconds":0.4,"end_seconds":4,
             "performance_markers":[{"id":"reaction","type":"reaction","time_seconds":0.4}]}]}
    def test_pipeline_and_recommendations(self):
        report=analyze_project(self.project())
        codes={f["code"] for f in report["findings"]}
        self.assertIn("VERY_SHORT_SHOT_REVIEW",codes)
        self.assertIn("PERFORMANCE_MARKER_NEAR_CUT",codes)
        self.assertTrue(report["recommendations"])
        self.assertIn("Pacing and Rhythm Report",render_markdown(report))
    def test_no_music_is_supported(self):
        p=self.project(); p.pop("music")
        self.assertFalse(analyze_project(p)["music_alignment"]["available"])
    def test_bad_marker_type_rejected(self):
        p=self.project(); p["performance_markers"]=[{"type":"mind_reading","time_seconds":1}]
        with self.assertRaises(ValueError): analyze_project(p)

if __name__=="__main__": unittest.main()
