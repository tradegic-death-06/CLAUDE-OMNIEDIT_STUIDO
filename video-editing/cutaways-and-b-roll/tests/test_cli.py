import json
from pathlib import Path
from cutaways_broll.cli import main
ROOT=Path(__file__).resolve().parents[1]

def test_json_cli_writes_parseable_report(tmp_path):
    output=tmp_path/"report.json"
    code=main([str(ROOT/"examples"/"coffee_production.json"),"--format","json","--output",str(output)])
    assert code==0
    report=json.loads(output.read_text())
    assert report["project"]["title"]=="Coffee Production"

def test_markdown_cli_writes_report(tmp_path):
    output=tmp_path/"report.md"
    assert main([str(ROOT/"examples"/"coffee_production.json"),"--format","markdown","--output",str(output)])==0
    assert "## Recommendations" in output.read_text()

def test_cli_rejects_invalid_json(tmp_path, capsys):
    bad=tmp_path/"bad.json"; bad.write_text("{")
    assert main([str(bad)])==2
    assert "error:" in capsys.readouterr().err
