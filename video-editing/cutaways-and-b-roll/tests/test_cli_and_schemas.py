import json

import pytest

from conftest import ROOT, asset, project
from cutaways_broll import analyze_project
from cutaways_broll.cli import main
from cutaways_broll.report_engine import to_json, to_markdown

jsonschema = pytest.importorskip("jsonschema")


def load(name):
    return json.loads((ROOT / "schemas" / name).read_text())


@pytest.mark.parametrize("name", ["coffee_production.json", "unsupported_claim.json"])
def test_examples_match_input_schema_and_report_schema(name):
    data = json.loads((ROOT / "examples" / name).read_text())
    jsonschema.validate(data, load("project.schema.json"))
    jsonschema.validate(analyze_project(data), load("report.schema.json"))


def test_schemas_are_valid_schemas():
    for n in ("project.schema.json", "report.schema.json"):
        jsonschema.Draft202012Validator.check_schema(load(n))


def test_input_schema_rejects_unknown_key_and_bool_number():
    bad = project(); bad["b_roll"][0]["illustrative_only"] = True
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, load("project.schema.json"))
    bad = project(); bad["b_roll"][0]["duration"] = True
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, load("project.schema.json"))


def test_report_schema_covers_blocked_and_gap_reports(claim_example):
    jsonschema.validate(analyze_project(claim_example), load("report.schema.json"))


def test_json_and_markdown_render(example):
    r = analyze_project(example)
    assert json.loads(to_json(r))["schema_version"] == "2.0"
    md = to_markdown(r)
    assert "## Timeline" in md and "B001" in md and "Metadata only" in md


def test_markdown_shows_blocked_and_gap(claim_example):
    md = to_markdown(analyze_project(claim_example))
    assert "GAP" in md and "blocked B010" in md


def run(tmp_path, data, *args):
    p = tmp_path / "in.json"; p.write_text(json.dumps(data))
    return main([str(p), *args])


def test_cli_exit_codes(tmp_path, example, claim_example, capsys):
    out = tmp_path / "r.json"
    assert run(tmp_path, example, "--output", str(out)) == 0
    assert json.loads(out.read_text())["project"]["title"] == "Coffee Production"
    assert run(tmp_path, claim_example) == 0
    assert run(tmp_path, claim_example, "--fail-on", "error") == 1
    capsys.readouterr()
    assert run(tmp_path, project(), "--fail-on", "warning") == 0


def test_cli_fail_on_warning(tmp_path):
    data = project(assets=[asset(rights="unknown")])
    assert run(tmp_path, data, "--fail-on", "error") == 0
    assert run(tmp_path, data, "--fail-on", "warning") == 1


def test_cli_invalid_input(tmp_path, capsys):
    bad = tmp_path / "bad.json"; bad.write_text("{")
    assert main([str(bad)]) == 2
    assert "error:" in capsys.readouterr().err
    assert run(tmp_path, {"project": {}, "a_roll": [], "b_roll": [1]}) == 2
    assert main([str(tmp_path / "nope.json")]) == 2


def test_cli_markdown_and_profiles_file(tmp_path, example):
    prof = tmp_path / "p.json"
    prof.write_text(json.dumps({"profiles": {"documentary": {"hold_min": 1, "hold_max": 2}}}))
    out = tmp_path / "r.md"
    assert run(tmp_path, example, "--format", "markdown", "--profiles", str(prof), "--output", str(out)) == 0
    assert "Timeline" in out.read_text()
    assert run(tmp_path, example, "--profiles", str(tmp_path / "missing.json")) == 2
