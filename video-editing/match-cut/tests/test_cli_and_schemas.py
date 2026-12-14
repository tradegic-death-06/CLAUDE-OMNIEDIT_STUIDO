import json
from pathlib import Path

import pytest

from scripts.match_engine import analyze_sequence
from scripts.report_engine import main, render_markdown

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "match-cut-analysis.json"


def load(p):
    return json.loads(Path(p).read_text())


def test_template_and_report_match_the_schemas(template):
    jsonschema = pytest.importorskip("jsonschema")
    referencing = pytest.importorskip("referencing")
    from referencing import Registry, Resource
    registry = Registry().with_resources([(f"{n}.schema.json", Resource.from_contents(load(ROOT / "schemas" / f"{n}.schema.json")))
                                          for n in ("shot", "match-candidate", "analysis-report", "sequence")])
    jsonschema.Draft202012Validator(load(ROOT / "schemas" / "sequence.schema.json"), registry=registry).validate(load(TEMPLATE))
    report = analyze_sequence(load(TEMPLATE))
    jsonschema.Draft202012Validator(load(ROOT / "schemas" / "analysis-report.schema.json"), registry=registry).validate(report)


def test_every_schema_is_valid():
    jsonschema = pytest.importorskip("jsonschema")
    for p in (ROOT / "schemas").glob("*.json"):
        schema = load(p)
        jsonschema.validators.validator_for(schema).check_schema(schema)


def test_cli_works_without_a_settings_file(capsys):
    assert main([str(TEMPLATE)]) == 0
    assert json.loads(capsys.readouterr().out)["candidate_count"] == 2


def test_cli_with_settings_and_profile(capsys):
    assert main([str(TEMPLATE), "--settings", str(ROOT / "config" / "match-cut-profiles.json"), "--profile", "audio_led"]) == 0
    assert json.loads(capsys.readouterr().out)["profile"] == "audio_led"


def test_cli_markdown(tmp_path):
    out = tmp_path / "r.md"
    assert main([str(TEMPLATE), "--format", "markdown", "--output", str(out)]) == 0
    text = out.read_text()
    assert "SHOT_A -> SHOT_B — strong_match" in text and "### Adjustments" in text and "## Limits" in text


def test_markdown_renderer_directly(template):
    assert "Mean score" in render_markdown(analyze_sequence(template))


def test_fail_on_levels(tmp_path):
    assert main([str(TEMPLATE), "--fail-on", "critical"]) == 0
    sparse = tmp_path / "s.json"
    sparse.write_text(json.dumps({"title": "x", "shots": [{"id": "a"}, {"id": "b"}]}))
    assert main([str(sparse), "--fail-on", "weak"]) == 1
    assert main([str(sparse)]) == 0


def test_cli_errors_exit_two(tmp_path, capsys):
    bad = tmp_path / "bad.json"
    bad.write_text("{nope")
    assert main([str(bad)]) == 2
    bad.write_text(json.dumps({"title": "x", "shots": [{"id": "a"}]}))
    assert main([str(bad)]) == 2 and "at least two" in capsys.readouterr().err
    assert main([str(TEMPLATE), "--settings", str(tmp_path / "gone.json")]) == 2
    assert main([str(TEMPLATE), "--profile", "nope"]) == 2
