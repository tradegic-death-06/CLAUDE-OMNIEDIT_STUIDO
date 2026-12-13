import json
import pytest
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


def test_examples_validate_against_the_input_schema():
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads((ROOT / "schemas" / "action_input.schema.json").read_text())
    jsonschema.validators.validator_for(schema).check_schema(schema)
    for name in ("matched_action.json", "mismatched_action.json"):
        jsonschema.validate(json.loads((ROOT / "examples" / name).read_text()), schema)


def test_schema_rejects_what_the_engine_rejects():
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads((ROOT / "schemas" / "action_input.schema.json").read_text())
    data = json.loads((ROOT / "examples" / "matched_action.json").read_text())
    data["analysis_options"]["editorial_intent"] = "nope"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, schema)
    data = json.loads((ROOT / "examples" / "matched_action.json").read_text())
    data["shots"][0]["action_events"][0]["position"] = [1]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, schema)


def test_markdown_report_lists_edit_and_limitations(tmp_path):
    out = tmp_path / "r.md"
    assert main([str(ROOT / "examples/mismatched_action.json"), "--format", "markdown", "--output", str(out)]) == 0
    text = out.read_text()
    assert "leave A at frame 25, enter B at frame 12" in text and "## Limitations" in text
    assert "weak_candidates_only" in text


def test_cli_rejects_unknown_keys_with_exit_two(tmp_path, capsys):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"shots": [], "typo": 1}))
    assert main([str(bad)]) == 2 and "unknown keys" in capsys.readouterr().err
