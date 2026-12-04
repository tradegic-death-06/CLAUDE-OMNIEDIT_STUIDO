import json,pytest
from jsonschema import Draft202012Validator
from omniedit_common import Finding,Report,Shot,Timeline,Transition,schema_text,adapt_shared_timeline
from omniedit_common.validation import validate_timeline,timeline_from_legacy
from omniedit_common.timeline import seconds_to_frames,frames_to_seconds,derive_duration
from omniedit_common.reporting import render_json,render_markdown
def sample(): return Timeline([Shot("a",0,1),Shot("b",1,2)],[Transition("t","a","b",1)],2,24,"Demo")
def test_round_trip():
 t=sample(); assert validate_timeline(t)==t; assert Timeline.from_dict(t.to_dict())==t; assert derive_duration(t)==2
def test_legacy_adapter():
 t=timeline_from_legacy({"shots":[{"id":"a","start_seconds":0,"end_seconds":1},{"id":"b","start_seconds":1,"end_seconds":2}],"duration_seconds":2}); assert t.shots[1].start==1
def test_shared_timeline_adapter_preserves_metadata_and_maps_fields():
 raw={"title":"Shared","duration":2,"frame_rate":24,"shots":[{"id":"a","start":0,"end":1,"features":{"mood":"calm"}},{"id":"b","start":1,"end":2,"tags":["close"]}]}
 out=adapt_shared_timeline(raw,start_field="start_seconds",end_field="end_seconds",duration_field="duration_seconds",time_field="time_seconds")
 assert out["duration_seconds"]==2 and out["shots"][0]["features"]["mood"]=="calm"
 assert out["shots"][1]["start_seconds"]==1 and out["shots"][1]["time_seconds"]==1
@pytest.mark.parametrize("p",[{"shots":[]},{"shots":[{"id":"x","start":0,"end":1},{"id":"x","start":1,"end":2}]},{"shots":[{"id":"x","start":2,"end":1}]},{"shots":[{"id":"x","start":0,"end":3}],"duration":2}])
def test_invalid(p):
 with pytest.raises(ValueError): validate_timeline(Timeline.from_dict(p))
def test_frames():
 assert seconds_to_frames(1,23.976)==24; assert seconds_to_frames(1,25,"floor")==25; assert frames_to_seconds(48,24)==2
 assert seconds_to_frames(0.5,1,"nearest_even")==0
 assert seconds_to_frames(1.5,1,"nearest_even")==2
def test_report():
 r=Report("Demo",[Finding("warning","GAP","Gap")],{"score":None},[],[]); assert '"title": "Demo"' in render_json(r); assert "GAP" in render_markdown(r); assert "unknown" in render_markdown(r)
def test_packaged_schema_resolution():
 s=json.loads(schema_text("shot")); t=json.loads(schema_text("timeline")); r=json.loads(schema_text("report"))
 Draft202012Validator.check_schema(s); Draft202012Validator.check_schema(t); Draft202012Validator.check_schema(r)
 Draft202012Validator(t).validate(sample().to_dict()); Draft202012Validator(s).validate(Shot("s",0,1).to_dict()); Draft202012Validator(r).validate(Report("R").to_dict())

def test_timeline_from_legacy_does_not_sort_input():
    with pytest.raises(ValueError,match="ordered"):
        timeline_from_legacy({"shots":[{"id":"b","start":1,"end":2},{"id":"a","start":0,"end":1}]})

def test_shared_adapter_does_not_invent_duration_or_resolve_conflicts():
    raw={"title":"No duration","shots":[{"id":"a","start":0,"end":1}]}
    adapted=adapt_shared_timeline(raw)
    assert "duration_seconds" not in adapted
    with pytest.raises(ValueError,match="Conflicting duration"):
        adapt_shared_timeline({"shots":[{"id":"a","start":0,"end":1}],"duration":5,"duration_seconds":9})

def test_shared_adapter_preserves_explicit_match_timestamp():
    raw={"shots":[{"id":"a","start":0,"end":1,"time_seconds":0.4}]}
    adapted=adapt_shared_timeline(raw,time_field="time_seconds",strict=False)
    assert adapted["shots"][0]["time_seconds"]==0.4


def test_report_json_rejects_non_finite_numbers():
 with pytest.raises(ValueError): render_json({"title":"Invalid","scores":{"score":float("nan")}})


def test_common_cli_helpers(tmp_path, capsys):
    import argparse
    from omniedit_common.cli import add_output_arguments, emit_text, load_json_object
    parser = argparse.ArgumentParser()
    add_output_arguments(parser, default_format="markdown", include_profile=False)
    args = parser.parse_args(["--output", str(tmp_path / "nested" / "report.md")])
    assert args.format == "markdown"
    assert not hasattr(args, "profile")
    emit_text("report", args.output)
    assert (tmp_path / "nested" / "report.md").read_text() == "report" + chr(10)
    with pytest.raises(ValueError, match="does not exist"):
        load_json_object(tmp_path / "missing.json")
    emit_text("stdout")
    assert capsys.readouterr().out == "stdout" + chr(10)
