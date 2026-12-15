import json
import subprocess
import sys

import pytest

from conftest import ROOT, shot
from scripts.smash_cut_engine import analyze, main

jsonschema = pytest.importorskip("jsonschema")
referencing = pytest.importorskip("referencing")


def run(tmp_path, data, *args):
    f = tmp_path / "in.json"
    f.write_text(json.dumps(data))
    return main([str(f), *args])


def registry():
    from referencing import Registry, Resource
    reg = Registry()
    for p in (ROOT / "schemas").glob("*.json"):
        doc = json.loads(p.read_text())
        reg = reg.with_resource(doc["$id"], Resource.from_contents(doc))
    return reg


def validator(name):
    doc = json.loads((ROOT / "schemas" / name).read_text())
    return jsonschema.Draft202012Validator(doc, registry=registry())


def test_report_validates_against_schema(template, pair):
    v = validator("analysis-report.schema.json")
    for data in (template, pair, {"shots": [shot("a", 0, 2), shot("b", 2, 4)]}):
        errs = list(v.iter_errors(analyze(data)))
        assert not errs, errs[:2]


def test_schema_ids_are_not_typo_ed():
    for p in (ROOT / "schemas").glob("*.json"):
        assert "omnieedit" not in p.read_text()


def test_shot_schema_is_strict_and_matches_engine(template):
    v = validator("shot.schema.json")
    assert not list(v.iter_errors(template["shots"][0]))
    assert list(v.iter_errors({**template["shots"][0], "loudnes_db": 1}))
    assert list(v.iter_errors({"id": "x", "start": 0}))


def test_template_is_valid_for_engine_and_schema(template):
    assert analyze(template)["transition_count"] == len(template["shots"]) - 1


def test_cli_json_markdown_and_output(tmp_path, template, capsys):
    assert run(tmp_path, template) == 0
    assert json.loads(capsys.readouterr().out)["schema_version"] == "2.0"
    assert run(tmp_path, template, "--format", "markdown") == 0
    assert "# Smash-cut analysis" in capsys.readouterr().out
    out = tmp_path / "r.json"
    assert run(tmp_path, template, "--output", str(out)) == 0 and json.loads(out.read_text())["profile"] == "balanced"


def test_cli_profile_selection(tmp_path, template, capsys):
    assert run(tmp_path, template, "--profile-name", "drama") == 0
    assert json.loads(capsys.readouterr().out)["profile"] == "drama"
    assert run(tmp_path, template, "--profile-name", "comedy", "--profiles-config", str(ROOT / "config" / "smash-cut-profiles.json")) == 0
    assert json.loads(capsys.readouterr().out)["profile"] == "comedy"
    custom = tmp_path / "p.json"
    custom.write_text(json.dumps({"smash_cut_threshold": 30}))
    assert run(tmp_path, template, "--profile", str(custom)) == 0


def test_cli_exit_codes(tmp_path, template, capsys):
    with pytest.raises(SystemExit) as e:
        run(tmp_path, {"shots": []})
    assert e.value.code == 2 and "error:" in capsys.readouterr().err
    with pytest.raises(SystemExit) as e:
        main([str(tmp_path / "missing.json")])
    assert e.value.code == 2
    bad = tmp_path / "bad.json"; bad.write_text("{nope")
    with pytest.raises(SystemExit) as e:
        main([str(bad)])
    assert e.value.code == 2
    sparse = {"shots": [shot("a", 0, 2), shot("b", 2, 4)]}
    assert run(tmp_path, sparse) == 0
    capsys.readouterr()
    assert run(tmp_path, sparse, "--fail-on", "warning") == 1


def test_cli_works_from_any_directory(tmp_path, template):
    f = tmp_path / "in.json"; f.write_text(json.dumps(template))
    r = subprocess.run([sys.executable, "-m", "scripts.smash_cut_engine", str(f)], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0 and json.loads(r.stdout)["schema_version"] == "2.0"
