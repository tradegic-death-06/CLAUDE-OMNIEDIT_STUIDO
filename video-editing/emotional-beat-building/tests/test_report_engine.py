import unittest
from scripts.emotional_engine import analyze_project
from scripts.report_engine import render_markdown

class ReportTests(unittest.TestCase):
    def project(self):
        return {"title":"Test","duration_seconds":4,"beats":[
            {"id":"a","start_seconds":0,"end_seconds":2,"emotions":["calm"],"intensity":2},
            {"id":"b","start_seconds":2,"end_seconds":4,"emotions":["joy"],"intensity":7,"transition_rationale":"A positive reveal"}
        ]}

    def test_complete_pipeline(self):
        report = analyze_project(self.project())
        self.assertEqual(report["beat_count"], 2)
        self.assertEqual(report["report_version"], "1.0")
        self.assertIn("Emotional Beat Building Report", render_markdown(report))
        self.assertIn("recommendations", report)

    def test_mixed_emotions_are_preserved(self):
        p = self.project()
        p["beats"][0]["emotions"] = ["fear", "hope"]
        report = analyze_project(p)
        self.assertEqual(report["beats"][0]["emotions"], ["fear", "hope"])

    def test_invalid_project_fails_clearly(self):
        p = self.project()
        p["beats"][0]["intensity"] = -1
        with self.assertRaises(ValueError): analyze_project(p)

if __name__ == "__main__": unittest.main()
