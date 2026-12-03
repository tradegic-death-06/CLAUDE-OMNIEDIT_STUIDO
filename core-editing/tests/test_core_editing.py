import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.core_editing import audit, make_report, inventory, probe, validate, write_json, write_markdown


class CoreEditingTests(unittest.TestCase):
    def test_inventory_counts_supported_media(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "clip.mp4").write_bytes(b"video")
            (root / "track.wav").write_bytes(b"audio")
            (root / "notes.txt").write_text("ignore")
            result = inventory(root, use_probe=False)
            self.assertEqual(result["totals"]["files"], 2)
            self.assertEqual(result["totals"]["video"], 1)
            self.assertEqual(result["totals"]["audio"], 1)
            self.assertEqual(result["totals"]["bytes"], 10)

    def test_inventory_rejects_missing_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                inventory(Path(tmp) / "missing", use_probe=False)

    def test_ffprobe_uses_argument_list_and_parses_json(self):
        fake = {"format": {"duration": "12.5"}, "streams": []}
        completed = type("Completed", (), {"returncode": 0, "stdout": json.dumps(fake), "stderr": ""})()
        with patch("scripts.core_editing.shutil.which", return_value="/usr/bin/ffprobe"), \
             patch("scripts.core_editing.subprocess.run", return_value=completed) as run:
            result = probe(Path("sample file.mp4"))
        self.assertEqual(result["format"]["duration"], "12.5")
        self.assertIsInstance(run.call_args.args[0], list)
        self.assertIn("sample file.mp4", run.call_args.args[0])

    def test_validation_detects_missing_video_stream(self):
        data = {"files": [{"path": "bad.mp4", "kind": "video",
                           "probe": {"format": {"duration": "4"},
                                     "streams": [{"codec_type": "audio"}]}}]}
        self.assertIn("VIDEO_STREAM_MISSING", [f.code for f in validate(data)])

    def test_validation_detects_frame_rate_mismatch(self):
        data = {"files": [{"path": "clip.mp4", "kind": "video",
                           "probe": {"format": {"duration": "4"},
                                     "streams": [{"codec_type": "video", "width": 1920,
                                                  "height": 1080, "avg_frame_rate": "24/1"}]}}]}
        findings = validate(data, {"expected_frame_rate": 30})
        self.assertIn("FRAME_RATE_MISMATCH", [f.code for f in findings])

    def test_audit_is_read_only_and_reports_empty_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "empty.mov").write_bytes(b"")
            result = audit(root)
            self.assertEqual(result["summary"]["empty_files"], 1)
            self.assertEqual((root / "empty.mov").stat().st_size, 0)
            self.assertTrue(result["limitations"])

    def test_report_writers_create_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = make_report(findings=[])
            json_path, md_path = root / "report.json", root / "report.md"
            write_json(report, json_path)
            write_markdown(report, md_path)
            self.assertEqual(json.loads(json_path.read_text())["report_type"], "core_editing_report")
            self.assertIn("# Core Editing Technical Report", md_path.read_text())


if __name__ == "__main__":
    unittest.main()
