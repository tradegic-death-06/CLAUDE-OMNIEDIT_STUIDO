import json
import tempfile
import unittest
from pathlib import Path

from scripts.story_analyzer import analyze_story, load_story, render_markdown


class StoryAnalyzerTests(unittest.TestCase):
    def test_empty_scenes_produces_error(self):
        report = analyze_story({"title": "Empty", "format": "fiction", "scenes": []})
        self.assertEqual(report["summary"]["errors"], 1)
        self.assertEqual(report["findings"][0]["code"], "SCENES_EMPTY")

    def test_valid_outline_counts_scenes_and_duration(self):
        story = {
            "title": "A short story",
            "format": "fiction",
            "central_question": "Will the plan work?",
            "scenes": [
                {"id": "A", "title": "Start", "summary": "A plan begins.", "duration_seconds": 12},
                {"id": "B", "title": "Test", "summary": "The plan is tested.", "duration_seconds": 18, "change": "The risk is clear."}
            ]
        }
        report = analyze_story(story)
        self.assertEqual(report["summary"]["scene_count"], 2)
        self.assertEqual(report["summary"]["known_duration_seconds"], 30.0)
        self.assertEqual(report["summary"]["errors"], 0)

    def test_duplicate_ids_are_errors(self):
        scene = {"id": "S1", "title": "A", "summary": "First"}
        report = analyze_story({"scenes": [scene, dict(scene)]})
        self.assertIn("SCENE_ID_DUPLICATE", {f["code"] for f in report["findings"]})

    def test_invalid_duration_is_error(self):
        scene = {"id": "S1", "title": "A", "summary": "First", "duration_seconds": -2}
        report = analyze_story({"scenes": [scene]})
        self.assertIn("DURATION_INVALID", {f["code"] for f in report["findings"]})

    def test_documentary_missing_evidence_is_flagged(self):
        scene = {"id": "D1", "title": "Interview", "summary": "A claim is introduced."}
        report = analyze_story({"format": "documentary", "scenes": [scene]})
        self.assertIn("DOCUMENTARY_EVIDENCE_UNREFERENCED", {f["code"] for f in report["findings"]})

    def test_markdown_report_contains_title_and_limits(self):
        report = analyze_story({"title": "Test Film", "format": "fiction", "scenes": []})
        markdown = render_markdown(report)
        self.assertIn("Test Film", markdown)
        self.assertIn("Limitations", markdown)

    def test_load_story_reads_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "story.json"
            path.write_text(json.dumps({"title": "Loaded", "scenes": []}), encoding="utf-8")
            self.assertEqual(load_story(path)["title"], "Loaded")

    def test_non_array_scenes_is_rejected(self):
        with self.assertRaises(ValueError):
            analyze_story({"scenes": {}})


if __name__ == "__main__":
    unittest.main()
