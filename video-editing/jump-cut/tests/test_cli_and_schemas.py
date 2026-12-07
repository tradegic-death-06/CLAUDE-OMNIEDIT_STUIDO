import json
import subprocess
import sys
from pathlib import Path

import pytest

from jump_cut import analyze
from jump_cut.engine import main

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "jump-cut-analysis.json"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_template_validates_against_the_input_schema():
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.validate(load(TEMPLATE), load(ROOT / "schemas" / "input.schema.json"))


def test_report_validates_against_the_report_schema_for_every_intent():
    jsonschema = pytest.importorskip("jsonschema")
    schema = load(ROOT / "schemas" / "report.schema.json")
    for intent in ("tighten", "time_compress", "stylistic"):
        data = load(TEMPLATE)
        data["intent"] = intent
        jsonschema.validate(analyze(data), schema)


def test_both_schemas_are_valid_json_schema():
    jsonschema = pytest.importorskip("jsonschema")
    for name in ("input", "report"):
        schema = load(ROOT / "schemas" / f"{name}.schema.json")
        jsonschema.validators.validator_for(schema).check_schema(schema)


def test_template_exercises_every_headline_verdict():
    verdicts = {t["verdict"] for t in analyze(load(TEMPLATE))["transitions"]}
    assert {"clean", "continuous_edit", "needs_treatment", "reject"} <= verdicts


def test_cli_json_output_and_exit_code(tmp_path, capsys):
    assert main([str(TEMPLATE)]) == 0
    assert json.loads(capsys.readouterr().out)["schema_version"] == "1.0"


def test_cli_markdown_to_file(tmp_path):
    out = tmp_path / "report.md"
    assert main([str(TEMPLATE), "--format", "markdown", "--output", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert text.startswith("# Jump-cut analysis") and "## Limitations" in text


@pytest.mark.parametrize("level,expected", [("needs_treatment", 1), ("reject", 1)])
def test_cli_fail_on_returns_one_for_the_template(level, expected):
    assert main([str(TEMPLATE), "--fail-on", level]) == expected


def test_cli_fail_on_returns_zero_for_a_clean_request(tmp_path, pair_factory):
    path = tmp_path / "ok.json"
    path.write_text(json.dumps(pair_factory()))
    assert main([str(path), "--fail-on", "needs_treatment"]) == 0


def test_cli_reports_bad_input_with_exit_two(tmp_path, capsys):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    assert main([str(bad)]) == 2
    assert "cannot read input" in capsys.readouterr().err
    bad.write_text(json.dumps({"segments": []}))
    assert main([str(bad)]) == 2


def test_cli_refuses_to_overwrite_its_input(tmp_path, pair_factory):
    path = tmp_path / "in.json"
    path.write_text(json.dumps(pair_factory()))
    assert main([str(path), "--output", str(path)]) == 2
    assert json.loads(path.read_text())["project"] == "t"


def test_cli_loads_a_named_profile_from_the_bundled_catalogue(capsys):
    assert main([str(TEMPLATE), "--profile-name", "interview"]) == 0
    assert json.loads(capsys.readouterr().out)["profile"] == "interview"


def test_cli_rejects_unknown_profile(capsys):
    assert main([str(TEMPLATE), "--profile-name", "nope"]) == 2


def test_module_entry_point_runs():
    done = subprocess.run([sys.executable, "-m", "jump_cut", str(TEMPLATE), "--format", "markdown"],
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 0 and "Jump-cut analysis" in done.stdout
