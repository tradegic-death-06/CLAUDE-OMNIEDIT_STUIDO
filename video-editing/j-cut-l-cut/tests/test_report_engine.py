import json
import tempfile
import unittest
from pathlib import Path
from scripts.jl_engine import analyze_project
from scripts.report_engine import render_markdown, main

class ReportTests(unittest.TestCase):
    def project(self):
        return {"title":"Test","duration_seconds":4,"frame_rate":25,
            "shots":[{"id":"A","start_seconds":0,"end_seconds":2},{"id":"B","start_seconds":2,"end_seconds":4}],
            "audio_segments":[{"id":"j","source_shot_id":"B","role":"dialogue","start_seconds":1.5,"end_seconds":4}]}
    def test_report_counts_and_markdown(self):
        r=analyze_project(self.project());m=render_markdown(r)
        self.assertEqual(r["classification_counts"]["J"],1)
        self.assertIn("J-Cut and L-Cut Analysis",m)
        self.assertIn("lead 500.0ms",m)
    def test_cli_json_and_markdown_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            inp=Path(d)/"input.json";outj=Path(d)/"out.json";outm=Path(d)/"out.md"
            inp.write_text(json.dumps(self.project()),encoding="utf-8")
            self.assertEqual(main([str(inp),"--format","json","--output",str(outj)]),0)
            self.assertEqual(json.loads(outj.read_text())["classification_counts"]["J"],1)
            self.assertEqual(main([str(inp),"--format","markdown","--output",str(outm)]),0)
            self.assertIn("Transition analysis",outm.read_text())
    def test_bad_input_returns_exit_code_two(self):
        with tempfile.TemporaryDirectory() as d:
            inp=Path(d)/"bad.json";inp.write_text('{"bad":true}')
            with self.assertRaises(SystemExit) as e:main([str(inp)])
            self.assertEqual(e.exception.code,2)
if __name__=="__main__":unittest.main()
