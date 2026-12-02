import unittest
from scripts.report_engine import analyze_project, render_markdown

class DiagnosticsTests(unittest.TestCase):
    def project(self):
        return {"title":"Test","music":{"tempo_map":[
            {"start_seconds":0,"end_seconds":2,"bpm":120,"offset_seconds":0},
            {"start_seconds":2,"end_seconds":4,"bpm":100,"offset_seconds":2}],
            "phrases":[{"id":"p1","start_seconds":0,"end_seconds":2}]},
            "shots":[{"id":"a","start_seconds":0,"end_seconds":0.2},
            {"id":"b","start_seconds":0.2,"end_seconds":0.4},
            {"id":"c","start_seconds":0.4,"end_seconds":2.5,
             "performance_markers":[{"id":"reaction","type":"reaction","time_seconds":0.4,"duration_seconds":0.5}]}],
            "cut_alternatives":[{"id":"early","cut_time_seconds":0.3},{"id":"late","cut_time_seconds":0.6}]}
    def test_pipeline_and_recommendations(self):
        report=analyze_project(self.project())
        codes={f["code"] for f in report["findings"]}
        self.assertIn("VERY_SHORT_SHOT_REVIEW",codes)
        self.assertIn("PERFORMANCE_MARKER_NEAR_CUT",codes)
        self.assertIn("CUT_DURING_PERFORMANCE_EVENT",codes)
        self.assertIn("MUSICAL_TEMPO_MAP_PRESENT",codes)
        self.assertEqual(len(report["cut_alternative_comparison"]),2)
        self.assertTrue(report["recommendations"])
        self.assertIn("Pacing and Rhythm Report",render_markdown(report))
        self.assertEqual(report["report_version"],"2.0")
    def test_no_music_is_supported(self):
        project=self.project(); project.pop("music")
        self.assertFalse(analyze_project(project)["music_alignment"]["available"])
    def test_single_shot_sequence_handles_missing_rhythm_intervals(self):
        report=analyze_project({"title":"Still passage","shots":[
            {"id":"only","start_seconds":0,"end_seconds":2}]})
        self.assertEqual(report["rhythm_analysis"]["pattern"],"insufficient_data")
        self.assertEqual(report["findings"],[])
    def test_bad_cut_alternative_is_rejected(self):
        project=self.project(); project["cut_alternatives"]=[{"cut_time_seconds":999}]
        with self.assertRaises(ValueError): analyze_project(project)

if __name__=="__main__": unittest.main()
