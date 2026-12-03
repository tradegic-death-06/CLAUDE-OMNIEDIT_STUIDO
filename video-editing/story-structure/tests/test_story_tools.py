import unittest

from scripts.story_tools import (
    analyze_threads, build_advanced_report, compare_scene_order,
    dependency_graph, extract_beats, pacing_statistics
)


class AdvancedStoryToolsTests(unittest.TestCase):
    def setUp(self):
        self.story = {
            "title": "Bridge",
            "format": "documentary",
            "intended_duration_seconds": 300,
            "scenes": [
                {"id": "S1", "title": "Context", "summary": "The location is introduced.",
                 "duration_seconds": 60, "threads": ["community"]},
                {"id": "S2", "title": "Proposal", "summary": "A proposal is presented.",
                 "duration_seconds": 90, "depends_on": ["S1"], "threads": ["community", "engineers"]},
                {"id": "S3", "title": "Outcome", "summary": "The outcome is reviewed.",
                 "duration_seconds": 120, "depends_on": ["S2"], "threads": ["community"],
                 "beats": [{"id": "B1", "label": "Result", "summary": "The result is shown.", "duration_seconds": 45}]}
            ],
            "thread_resolutions": {"community": "Decision is recorded"}
        }

    def test_dependency_graph_topological_order(self):
        result = dependency_graph(self.story)
        self.assertFalse(result["has_cycle"])
        self.assertEqual(result["topological_order"], ["S1", "S2", "S3"])

    def test_dependency_cycle_detected(self):
        story = {"scenes": [
            {"id": "A", "depends_on": ["B"]},
            {"id": "B", "depends_on": ["A"]}
        ]}
        self.assertTrue(dependency_graph(story)["has_cycle"])

    def test_missing_dependency_reported(self):
        story = {"scenes": [{"id": "A", "depends_on": ["MISSING"]}]}
        self.assertEqual(len(dependency_graph(story)["missing_dependencies"]), 1)

    def test_beat_extraction_flattens_nested_and_scene_beats(self):
        result = extract_beats(self.story)
        self.assertEqual(result["beat_count"], 3)
        self.assertEqual(result["beats"][-1]["beat_id"], "B1")

    def test_order_comparison_checks_prerequisites(self):
        result = compare_scene_order(self.story, ["S2", "S1", "S3"])
        self.assertTrue(any(v["code"] == "DEPENDENCY_ORDER_VIOLATION"
                            for v in result["constraint_violations"]))

    def test_pacing_statistics_are_descriptive(self):
        result = pacing_statistics(self.story)
        self.assertEqual(result["known_total_seconds"], 270.0)
        self.assertEqual(result["median_scene_seconds"], 90.0)
        self.assertEqual(result["known_duration_variance_percent"], -10.0)

    def test_thread_report_uses_declared_metadata(self):
        result = analyze_threads(self.story)
        community = next(item for item in result["threads"] if item["thread"] == "community")
        self.assertTrue(community["resolution_declared"])
        engineers = next(item for item in result["threads"] if item["thread"] == "engineers")
        self.assertFalse(engineers["resolution_declared"])

    def test_complete_advanced_report(self):
        report = build_advanced_report(self.story)
        self.assertEqual(report["report_version"], "1.1")
        self.assertIn("beat_map", report)
        self.assertIn("story_threads", report)


if __name__ == "__main__":
    unittest.main()
