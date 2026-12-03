import json
from pathlib import Path
from cutting_on_action.cli import main

ROOT = Path(__file__).parents[1]
def test_json_cli(tmp_path):
    output = tmp_path / "report.json"
    assert main([str(ROOT / "examples/matched_action.json"), "--output", str(output)]) == 0
    assert json.loads(output.read_text())["summary"]["recommended_cut_count"] == 1

def test_markdown_cli(tmp_path):
    output = tmp_path / "report.md"
    assert main([str(ROOT / "examples/matched_action.json"), "--format", "markdown", "--output", str(output)]) == 0
    assert "Rank 1" in output.read_text()

def test_invalid_json_returns_two(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{")
    assert main([str(bad)]) == 2
