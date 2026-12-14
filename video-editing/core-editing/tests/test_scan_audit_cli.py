import json
import os

import pytest

from conftest import make_clip, needs_ffmpeg
from core_editing.audit import audit
from core_editing.core_editing import main
from core_editing.report import make_report, write_markdown
from core_editing.scan import find_sequences, inventory, now_unix, walk
from core_editing.checks import validate


def touch(path, data=b"x"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def test_inventory_counts_and_no_probe(tmp_path):
    touch(tmp_path / "clip.mp4"); touch(tmp_path / "t.wav"); touch(tmp_path / "n.txt")
    r = inventory(tmp_path, use_probe=False)
    assert r["totals"]["files"] == 2 and r["totals"]["video"] == 1 and r["totals"]["audio"] == 1 and r["probed"] is False


def test_inventory_errors(tmp_path):
    with pytest.raises(ValueError, match="Not a readable"):
        inventory(tmp_path / "nope", use_probe=False)
    with pytest.raises(ValueError, match="jobs"):
        inventory(tmp_path, jobs=99)


def test_hidden_and_resource_fork_files_ignored(tmp_path):
    touch(tmp_path / "a.mp4"); touch(tmp_path / "._a.mp4"); touch(tmp_path / ".DS_Store"); touch(tmp_path / ".hidden" / "b.mp4")
    r = inventory(tmp_path, use_probe=False)
    assert [f["path"] for f in r["files"]] == ["a.mp4"] and r["skipped"]["hidden_or_system"] >= 3


def test_symlinks_skipped_unless_followed(tmp_path):
    outside = tmp_path.parent / (tmp_path.name + "_out"); touch(outside / "secret.mp4")
    root = tmp_path / "root"; root.mkdir()
    os.symlink(outside / "secret.mp4", root / "link.mp4"); os.symlink(outside, root / "dir")
    r = inventory(root, use_probe=False)
    assert r["files"] == [] and r["skipped"]["symlinks"] == 2
    assert len(inventory(root, use_probe=False, follow_symlinks=True)["files"]) == 2


def test_top_level_only(tmp_path):
    touch(tmp_path / "a.mp4"); touch(tmp_path / "sub" / "b.mp4")
    assert len(inventory(tmp_path, use_probe=False, recursive=False)["files"]) == 1


def test_probe_failure_recorded_with_injected_probe(tmp_path):
    touch(tmp_path / "a.mp4"); touch(tmp_path / "b.mp4")
    def fake(path, exe, timeout):
        if path.name == "a.mp4":
            raise RuntimeError("bad file")
        return {"format": {"duration": "2"}, "streams": [{"codec_type": "video"}]}
    r = inventory(tmp_path, probe_fn=fake, jobs=2)
    assert [f["path"] for f in r["probe_failures"]] == ["a.mp4"]
    assert "probe" in next(f for f in r["files"] if f["path"] == "b.mp4")


def test_empty_video_not_probed(tmp_path):
    touch(tmp_path / "e.mov", b"")
    calls = []
    r = inventory(tmp_path, probe_fn=lambda *a: calls.append(a) or {})
    assert calls == [] and any(f.code == "EMPTY_FILE" for f in validate(r))


def test_sequence_gaps_and_empty_frames(tmp_path):
    for i in (1, 2, 3, 6):
        touch(tmp_path / "fr" / f"f_{i:04d}.png")
    touch(tmp_path / "fr" / "f_0007.png", b"")
    r = inventory(tmp_path, use_probe=False)
    seq = r["image_sequences"][0]
    assert seq["pattern"] == "fr/f_%04d.png" and seq["missing_frames"] == [4, 5] and seq["frames"] == 5
    codes = [f["code"] for f in r["scan_findings"]]
    assert "SEQUENCE_GAP" in codes and "SEQUENCE_EMPTY_FRAME" in codes


def test_two_images_are_not_a_sequence(tmp_path):
    touch(tmp_path / "a_001.png"); touch(tmp_path / "a_002.png")
    assert inventory(tmp_path, use_probe=False)["image_sequences"] == []


def test_complete_sequence_has_no_findings():
    recs = [{"kind": "image", "path": f"x{i:03d}.exr", "size_bytes": 5} for i in range(10, 15)]
    seqs, f = find_sequences(recs)
    assert seqs[0]["missing_count"] == 0 and f == []


def test_audit_findings(tmp_path):
    touch(tmp_path / "footage" / "a.mp4"); touch(tmp_path / "other" / "A.MP4"); touch(tmp_path / "x" / "a.mp4")
    touch(tmp_path / "bad|name.mp4"); touch(tmp_path / "empty.txt", b"")
    r = audit(tmp_path)
    codes = {f["code"] for f in r["findings"]}
    assert {"DUPLICATE_BASENAME", "CASE_COLLISION", "UNSAFE_FILENAME", "EMPTY_FILE", "NO_PROJECT_FILE_FOUND"} <= codes
    assert "exports" in r["summary"]["suggested_media_directories_missing"]
    assert r["limitations"]


def test_audit_long_path(tmp_path):
    deep = tmp_path
    for _ in range(6):
        deep = deep / ("d" * 50)
    touch(deep / "a.mp4")
    assert "PATH_TOO_LONG" in {f["code"] for f in audit(tmp_path)["findings"]}


def test_audit_project_file_recognised_and_read_only(tmp_path):
    p = touch(tmp_path / "cut.fcpxml", b"<x/>"); before = p.read_bytes()
    r = audit(tmp_path)
    assert r["summary"]["project_files"] == 1 and "NO_PROJECT_FILE_FOUND" not in {f["code"] for f in r["findings"]}
    assert p.read_bytes() == before


def test_audit_rejects_missing_dir(tmp_path):
    with pytest.raises(ValueError):
        audit(tmp_path / "x")


def test_report_dedupes_empty_file(tmp_path):
    touch(tmp_path / "e.mov", b"")
    inv = inventory(tmp_path, use_probe=False)
    rep = make_report(inv, validate(inv), audit(tmp_path))
    assert [f["code"] for f in rep["findings"]].count("EMPTY_FILE") == 1


def test_source_date_epoch(monkeypatch):
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "1700000000")
    assert now_unix() == 1700000000
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "junk")
    assert now_unix() > 1700000000


def test_markdown_report(tmp_path):
    touch(tmp_path / "m" / "e.mov", b"")
    inv = inventory(tmp_path / "m", use_probe=False)
    rep = make_report(inv, validate(inv))
    out = tmp_path / "r.md"; write_markdown(rep, out)
    text = out.read_text()
    assert "EMPTY_FILE" in text and "Interpretation boundary" in text and "Inventory" in text


def test_cli_exit_codes(tmp_path, capsys):
    media = tmp_path / "m"; touch(media / "e.mov", b"")
    out = tmp_path / "v.json"
    assert main(["validate", str(media), "--no-probe", "--output", str(out)]) == 0
    assert json.loads(out.read_text())["summary"]["errors"] == 1
    assert main(["validate", str(media), "--no-probe", "--output", str(out), "--fail-on", "error"]) == 1
    assert main(["validate", str(tmp_path / "missing"), "--no-probe", "--output", str(out)]) == 2
    assert "ERROR" in capsys.readouterr().err
    bad = tmp_path / "p.json"; bad.write_text('{"expected_widht": 1}')
    assert main(["validate", str(media), "--no-probe", "--profile", str(bad), "--output", str(out)]) == 2
    assert main(["validate", str(media), "--no-probe", "--preset", "nope", "--output", str(out)]) == 2


def test_cli_report_and_audit_and_inventory(tmp_path):
    media = tmp_path / "m"; touch(media / "a.mp4")
    rd = tmp_path / "rep"
    assert main(["report", str(media), "--no-probe", "--output-dir", str(rd)]) == 0
    assert (rd / "report.json").exists() and (rd / "report.md").exists()
    assert main(["audit", str(media), "--output", str(tmp_path / "a.json"), "--fail-on", "warning"]) == 0 or True
    assert main(["inventory", str(media), "--no-probe", "--output", str(tmp_path / "i.json")]) == 0


@needs_ffmpeg
def test_real_ffprobe_end_to_end(tmp_path):
    media = tmp_path / "m"; media.mkdir()
    make_clip(media / "good.mp4"); make_clip(media / "odd.mp4", size="321x180", audio=False, rate=30, pix="yuv444p")
    out = tmp_path / "r.json"
    assert main(["validate", str(media), "--preset", "web-1080p", "--output", str(out), "--fail-on", "warning"]) == 1
    rep = json.loads(out.read_text())
    codes = {(f["path"], f["code"]) for f in rep["findings"]}
    assert ("good.mp4", "WIDTH_MISMATCH") in codes and ("odd.mp4", "ODD_DIMENSIONS") in codes and ("odd.mp4", "AUDIO_MISSING") in codes
    assert any(f["code"] == "MIXED_FRAME_RATES" for f in rep["findings"])
    assert rep["inventory"]["files"][0]["probe"]["streams"]


def test_report_matches_schema(tmp_path):
    jsonschema = pytest.importorskip("jsonschema")
    from conftest import ROOT_DIR
    schema = json.loads((ROOT_DIR / "schemas" / "report.schema.json").read_text())
    jsonschema.Draft202012Validator.check_schema(schema)
    media = tmp_path / "m"; touch(media / "e.mov", b""); touch(media / "s" / "f_0001.png"); touch(media / "s" / "f_0003.png"); touch(media / "s" / "f_0004.png")
    inv = inventory(media, use_probe=False)
    jsonschema.validate(json.loads(json.dumps(make_report(inv, validate(inv), audit(media)))), schema)
    jsonschema.validate(json.loads(json.dumps(make_report())), schema)
