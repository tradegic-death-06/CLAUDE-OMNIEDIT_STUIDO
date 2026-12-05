"""Regression tests for catalog-driven skill discovery and CI batching."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import discover_skills


def sample_catalog(count=7):
    return [
        {"name": f"skill-{i}", "path": f"video-editing/skill-{i}",
         "distribution": f"skill-{i}", "package": f"skill_{i}"}
        for i in range(count)
    ]


def test_batches_never_exceed_matrix_limit_and_preserve_every_skill():
    paths = [f"video-editing/skill-{i}" for i in range(5000)]
    batches = discover_skills.build_batches(paths)
    flattened = [path for batch in batches for path in batch["skills"]]
    assert len(batches) <= 200
    assert flattened == paths
    assert all(batch["skills"] for batch in batches)


def test_small_catalog_keeps_one_skill_per_parallel_job():
    paths = [f"video-editing/skill-{i}" for i in range(9)]
    batches = discover_skills.build_batches(paths)
    assert len(batches) == 9
    assert all(len(batch["skills"]) == 1 for batch in batches)


def test_common_changes_select_every_skill(monkeypatch):
    catalog = sample_catalog()
    monkeypatch.setattr(discover_skills, "changed_files", lambda event: {"common/src/shared.py"})
    assert discover_skills.select_skills(catalog, "push") == sorted(x["path"] for x in catalog)


def test_skill_change_selects_only_that_skill(monkeypatch):
    catalog = sample_catalog()
    monkeypatch.setattr(discover_skills, "changed_files",
                        lambda event: {"video-editing/skill-3/scripts/engine.py"})
    assert discover_skills.select_skills(catalog, "push") == ["video-editing/skill-3"]


def test_schedule_and_manual_dispatch_select_all(monkeypatch):
    catalog = sample_catalog()
    monkeypatch.setattr(discover_skills, "changed_files", lambda event: None)
    assert discover_skills.select_skills(catalog, "schedule") == sorted(x["path"] for x in catalog)
    assert discover_skills.select_skills(catalog, "workflow_dispatch") == sorted(x["path"] for x in catalog)


def test_shared_report_and_timeline_engine_files_are_not_identical_copies():
    import hashlib
    root = Path(__file__).resolve().parents[1] / "video-editing"
    for filename in ("report_engine.py", "timeline_engine.py"):
        seen = {}
        for path in root.rglob(filename):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            seen.setdefault(digest, []).append(path.relative_to(root).as_posix())
        duplicates = [paths for paths in seen.values() if len(paths) > 1]
        assert not duplicates, f"Duplicate {filename} implementations: {duplicates}"


def test_push_discovery_uses_full_multi_commit_event_range(monkeypatch, tmp_path):
    event_file = tmp_path / "event.json"
    event_file.write_text('{"before":"abc123"}', encoding="utf-8")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_file))
    captured = {}

    class Result:
        stdout = "video-editing/skill-2/engine.py" + chr(10)

    def fake_run(command, **kwargs):
        captured["command"] = command
        return Result()

    monkeypatch.setattr(discover_skills.subprocess, "run", fake_run)
    assert discover_skills.changed_files("push") == {"video-editing/skill-2/engine.py"}
    assert captured["command"] == ["git", "diff", "--name-only", "abc123", "HEAD"]


def test_batch_builder_rejects_zero_batch_limit():
    import pytest
    with pytest.raises(ValueError, match="max_batches"):
        discover_skills.build_batches(["video-editing/skill-a"], max_batches=0)



def test_empty_changed_set_skips_skill_matrix_instead_of_running_everything(monkeypatch):
    catalog = sample_catalog()
    monkeypatch.setattr(discover_skills, "changed_files", lambda event: set())
    assert discover_skills.select_skills(catalog, "pull_request") == []
    assert discover_skills.build_batches([]) == [{"skills": []}]


def test_twenty_thousand_skills_still_produce_at_most_two_hundred_matrix_jobs():
    paths = [f"video-editing/skill-{i:05d}" for i in range(20_000)]
    batches = discover_skills.build_batches(paths)
    assert len(batches) <= 200 < 256
    assert sum(len(batch["skills"]) for batch in batches) == 20_000
    assert all(batch["skills"] for batch in batches)
