import json
from pathlib import Path

import pytest

from multicam_editing import analyze
from multicam_editing.engine import main

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "multicam-analysis.json"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def test_template_validates_against_the_input_schema():
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.validate(load(TEMPLATE), load(ROOT / "schemas" / "input.schema.json"))


def test_report_validates_against_the_report_schema_for_every_intent_and_profile():
    jsonschema = pytest.importorskip("jsonschema")
    from multicam_editing import load_profile
    schema = load(ROOT / "schemas" / "report.schema.json")
    for intent in ("conversation", "performance", "presentation"):
        for name in ("interview_panel", "live_music", "lecture_event"):
            data = load(TEMPLATE)
            data["intent"] = intent
            jsonschema.validate(analyze(data, load_profile(ROOT / "config" / "multicam-profiles.json", name)), schema)


def test_both_schemas_are_valid_json_schema():
    jsonschema = pytest.importorskip("jsonschema")
    for name in ("input", "report"):
        schema = load(ROOT / "schemas" / f"{name}.schema.json")
        jsonschema.validators.validator_for(schema).check_schema(schema)


def test_schema_rejects_what_the_validator_rejects(make):
    jsonschema = pytest.importorskip("jsonschema")
    schema = load(ROOT / "schemas" / "input.schema.json")
    data = make()
    data["angles"][0]["axis_side"] = "C"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, schema)


def test_template_exercises_every_headline_verdict_and_finding():
    report = analyze(load(TEMPLATE))
    verdicts = {t["verdict"] for t in report["transitions"]}
    assert {"clean", "needs_treatment", "reject", "no_switch"} <= verdicts
    assert {"speaker_change_late", "programme_unstable"} <= {f["code"] for f in report["program"]["findings"]}


def test_cli_json_output_and_exit_code(capsys):
    assert main([str(TEMPLATE)]) == 0
    assert json.loads(capsys.readouterr().out)["schema_version"] == "1.0"


def test_cli_markdown_to_file(tmp_path):
    out = tmp_path / "report.md"
    assert main([str(TEMPLATE), "--format", "markdown", "--output", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert text.startswith("# Multicam analysis") and "## Limitations" in text


@pytest.mark.parametrize("level", ["needs_treatment", "reject"])
def test_cli_fail_on_returns_one_for_the_template(level):
    assert main([str(TEMPLATE), "--fail-on", level]) == 1


def test_cli_fail_on_returns_zero_for_a_clean_request(tmp_path, make):
    path = tmp_path / "ok.json"
    path.write_text(json.dumps(make()))
    assert main([str(path), "--fail-on", "needs_treatment"]) == 0


def test_cli_reports_bad_input_with_exit_two(tmp_path, capsys):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    assert main([str(bad)]) == 2
    assert "cannot read input" in capsys.readouterr().err
    bad.write_text(json.dumps({"angles": [], "segments": []}))
    assert main([str(bad)]) == 2


def test_cli_refuses_to_overwrite_its_input(tmp_path, make):
    path = tmp_path / "in.json"
    path.write_text(json.dumps(make()))
    assert main([str(path), "--output", str(path)]) == 2
    assert json.loads(path.read_text())["project"] == "t"


def test_cli_profile_selection(tmp_path, make, capsys):
    path = tmp_path / "in.json"
    path.write_text(json.dumps(make()))
    assert main([str(path), "--profile-name", "live_music"]) == 0
    assert json.loads(capsys.readouterr().out)["profile"] == "live_music"
    assert main([str(path), "--profile-name", "nope"]) == 2
    assert "not found" in capsys.readouterr().err


def test_cli_custom_profile_file_and_missing_file(tmp_path, make, capsys):
    path = tmp_path / "in.json"
    path.write_text(json.dumps(make()))
    catalogue = tmp_path / "p.json"
    catalogue.write_text(json.dumps({"profiles": {"mine": {"hold": {"min_hold_s": 2}}}}))
    assert main([str(path), "--profile-file", str(catalogue), "--profile-name", "mine"]) == 0
    assert json.loads(capsys.readouterr().out)["profile"] == "mine"
    assert main([str(path), "--profile-file", str(tmp_path / "gone.json"), "--profile-name", "mine"]) == 2


def test_module_entry_point_runs():
    import subprocess
    import sys
    done = subprocess.run([sys.executable, "-m", "multicam_editing", str(TEMPLATE), "--format", "markdown"],
                          cwd=ROOT, capture_output=True, text=True)
    assert done.returncode == 0 and done.stdout.startswith("# Multicam analysis")
