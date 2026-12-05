from __future__ import annotations

import json
from pathlib import Path

import pytest

from omniedit_brain.retrieval import search_skills, clear_index_cache


def make_repo(root: Path):
    entries = [
        {"name": "j-cut-l-cut", "path": "video-editing/j-cut-l-cut"},
        {"name": "story-structure", "path": "video-editing/story-structure"},
        {"name": "match-cut", "path": "video-editing/match-cut"},
    ]
    (root / "skill-catalog.json").write_text(json.dumps({"schema_version": 1, "skills": entries}), encoding="utf-8")
    docs = {
        "j-cut-l-cut": "---\nname: j-cut-l-cut\ndescription: Plan J-cuts, L-cuts, split edits and audio-picture timing.\n---\n# J-Cut and L-Cut\n## Audio provenance\n## Picture boundary\n",
        "story-structure": "---\nname: story-structure\ndescription: Design narrative structures, scene order and story beats.\n---\n# Story Structure\n## Narrative progression\n## Scene function\n",
        "match-cut": "---\nname: match-cut\ndescription: Compare visual correspondence and match cut candidates.\n---\n# Match Cut\n## Graphic correspondence\n## Action continuity\n",
    }
    for name, text in docs.items():
        directory = root / "video-editing" / name
        directory.mkdir(parents=True)
        (directory / "SKILL.md").write_text(text, encoding="utf-8")


def test_bm25_retrieves_relevant_skill_and_compact_metadata(tmp_path):
    make_repo(tmp_path)
    results = search_skills("J-cut L-cut incoming audio prelap", root=tmp_path, top_k=2)
    assert results
    assert results[0]["name"] == "j-cut-l-cut"
    assert "Audio provenance" in results[0]["sections"]
    assert set(results[0]["matched_terms"]) & {"j-cut", "l-cut", "audio"}


def test_top_k_is_bounded_and_invalid_values_rejected(tmp_path):
    make_repo(tmp_path)
    assert len(search_skills("cut", root=tmp_path, top_k=1)) <= 1
    with pytest.raises(ValueError):
        search_skills("cut", root=tmp_path, top_k=0)
    with pytest.raises(ValueError):
        search_skills(" ", root=tmp_path)


def test_catalog_paths_cannot_escape_repository_root(tmp_path):
    outside = tmp_path.parent / "outside-skill"
    outside.mkdir()
    (outside / "SKILL.md").write_text("---\nname: outside\ndescription: secret match\n---\n# Outside", encoding="utf-8")
    (tmp_path / "skill-catalog.json").write_text(
        json.dumps({"skills": [{"name": "outside", "path": "../outside-skill"}]}),
        encoding="utf-8",
    )
    assert search_skills("secret match", root=tmp_path) == []


def test_empty_query_terms_return_no_matches(tmp_path):
    make_repo(tmp_path)
    assert search_skills("!!! ???", root=tmp_path) == []


def test_retrieval_cli_returns_json(tmp_path, capsys):
    make_repo(tmp_path)
    from omniedit_brain.retrieval_cli import main
    assert main(["J-cut incoming audio", "--root", str(tmp_path), "--top-k", "2"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["results"][0]["name"] == "j-cut-l-cut"


def test_persistent_index_cache_and_catalog_invalidation(tmp_path):
    from omniedit_brain.retrieval import clear_index_cache
    make_repo(tmp_path)
    clear_index_cache()
    first = search_skills("J-cut incoming audio", root=tmp_path)
    cache = tmp_path / ".omniedit-cache" / "retrieval-index-v1.json"
    assert cache.is_file()
    # Removing a referenced skill changes the fingerprint even if the catalog
    # remains byte-for-byte unchanged.
    (tmp_path / "video-editing" / "j-cut-l-cut" / "SKILL.md").unlink()
    second = search_skills("J-cut incoming audio", root=tmp_path)
    assert second == []
    # A catalog metadata change invalidates both catalog and retrieval indexes.
    catalog = json.loads((tmp_path / "skill-catalog.json").read_text(encoding="utf-8"))
    catalog["skills"] = catalog["skills"][1:]
    (tmp_path / "skill-catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
    clear_index_cache()
    assert search_skills("J-cut incoming audio", root=tmp_path) == []


def test_5000_skill_synthetic_retrieval_index_benchmark(tmp_path):
    import time
    from omniedit_brain.retrieval import clear_index_cache
    entries = []
    for i in range(5000):
        name = f"synthetic-skill-{i:05d}"
        relative = f"skills/{name}"
        folder = tmp_path / relative
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: editorial transition and pacing technique {i}\n---\n"
            f"# Technique {i}\n## Timing and rhythm\n",
            encoding="utf-8",
        )
        entries.append({"name": name, "path": relative})
    (tmp_path / "skill-catalog.json").write_text(json.dumps({"skills": entries}), encoding="utf-8")
    clear_index_cache()
    started = time.perf_counter()
    first = search_skills("editorial transition pacing", root=tmp_path, top_k=8)
    cold_seconds = time.perf_counter() - started
    started = time.perf_counter()
    second = search_skills("editorial transition pacing", root=tmp_path, top_k=8)
    warm_seconds = time.perf_counter() - started
    assert len(first) == 8
    assert first == second
    assert (tmp_path / ".omniedit-cache" / "retrieval-index-v1.json").is_file()
    # The warm path must reuse the process index; avoid fragile absolute timing
    # assertions across hosted CI hardware.
    assert warm_seconds < cold_seconds



def test_skill_file_edit_invalidates_cache_without_catalog_change(tmp_path):
    make_repo(tmp_path)
    clear_index_cache()
    first = search_skills("distinctive phrase", root=tmp_path)
    assert first == []
    skill = tmp_path / "video-editing" / "story-structure" / "SKILL.md"
    skill.write_text(
        "---\nname: story-structure\ndescription: distinctive phrase refresh marker\n---\n# Updated content\n",
        encoding="utf-8",
    )
    # Deliberately do not touch skill-catalog.json or clear the process cache.
    refreshed = search_skills("distinctive phrase", root=tmp_path)
    assert refreshed and refreshed[0]["name"] == "story-structure"


def test_poisoned_persistent_cache_path_is_rejected_and_rebuilt(tmp_path):
    make_repo(tmp_path)
    clear_index_cache()
    expected = search_skills("J-cut incoming audio", root=tmp_path)
    cache = tmp_path / ".omniedit-cache" / "retrieval-index-v1.json"
    payload = json.loads(cache.read_text(encoding="utf-8"))
    payload["documents"][0]["path"] = "../outside-skill"
    cache.write_text(json.dumps(payload), encoding="utf-8")
    clear_index_cache()
    rebuilt = search_skills("J-cut incoming audio", root=tmp_path)
    assert rebuilt == expected
    repaired = json.loads(cache.read_text(encoding="utf-8"))
    assert repaired["documents"][0]["path"] == "video-editing/j-cut-l-cut"


def test_corrupt_persistent_cache_is_rejected_and_rebuilt(tmp_path):
    make_repo(tmp_path)
    clear_index_cache()
    expected = search_skills("J-cut incoming audio", root=tmp_path)
    cache = tmp_path / ".omniedit-cache" / "retrieval-index-v1.json"
    cache.write_text("{not valid json", encoding="utf-8")
    clear_index_cache()
    assert search_skills("J-cut incoming audio", root=tmp_path) == expected
    json.loads(cache.read_text(encoding="utf-8"))


def test_cached_symlink_escape_is_rejected_and_rebuilt(tmp_path):
    make_repo(tmp_path)
    clear_index_cache()
    expected = search_skills("J-cut incoming audio", root=tmp_path)
    outside = tmp_path.parent / "outside-cache-skill"
    outside.mkdir()
    (outside / "SKILL.md").write_text("# outside", encoding="utf-8")
    link = tmp_path / "video-editing" / "linked-skill"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable on this platform")
    cache = tmp_path / ".omniedit-cache" / "retrieval-index-v1.json"
    payload = json.loads(cache.read_text(encoding="utf-8"))
    payload["documents"][0]["path"] = "video-editing/linked-skill"
    cache.write_text(json.dumps(payload), encoding="utf-8")
    clear_index_cache()
    assert search_skills("J-cut incoming audio", root=tmp_path) == expected


def test_read_only_cache_write_failure_does_not_break_retrieval(tmp_path, monkeypatch):
    import omniedit_brain.retrieval as retrieval
    make_repo(tmp_path)
    clear_index_cache()
    original_replace = retrieval.os.replace

    def deny_replace(*args, **kwargs):
        raise PermissionError("read-only cache")

    monkeypatch.setattr(retrieval.os, "replace", deny_replace)
    results = search_skills("J-cut incoming audio", root=tmp_path)
    assert results and results[0]["name"] == "j-cut-l-cut"
    monkeypatch.setattr(retrieval.os, "replace", original_replace)



def test_safe_skill_path_rejects_absolute_null_and_symlink_escape(tmp_path):
    from omniedit_brain.retrieval import _safe_skill_path
    make_repo(tmp_path)
    root = tmp_path.resolve()
    assert _safe_skill_path(root, "../outside-skill") is None
    assert _safe_skill_path(root, str(root / "video-editing" / "j-cut-l-cut")) is None
    assert _safe_skill_path(root, "video-editing/\x00invalid") is None

    outside = tmp_path.parent / "outside-path-target"
    outside.mkdir()
    (outside / "SKILL.md").write_text("# outside", encoding="utf-8")
    link = tmp_path / "video-editing" / "escaped"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable on this platform")
    assert _safe_skill_path(root, "video-editing/escaped") is None



@pytest.mark.skipif(__import__("os").environ.get("OMNIEDIT_RUN_RETRIEVAL_BENCHMARK") != "1",
                    reason="run explicitly in CI to report 20k-skill benchmark metrics")
def test_20000_skill_warm_query_latency_and_memory_benchmark(tmp_path):
    import os
    import statistics
    import time
    import tracemalloc
    from omniedit_brain.retrieval import clear_index_cache

    entries = []
    for i in range(20_000):
        name = f"synthetic-skill-{i:05d}"
        relative = f"skills/{name}"
        folder = tmp_path / relative
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: editorial transition pacing technique {i}\n---\n"
            f"# Editorial transition {i}\n## Pacing and timing\n",
            encoding="utf-8",
        )
        entries.append({"name": name, "path": relative})

    catalog_path = tmp_path / "skill-catalog.json"
    catalog_path.write_text(json.dumps({"schema_version": 1, "skills": entries[:5_000]}), encoding="utf-8")
    clear_index_cache()
    search_skills("editorial transition pacing", root=tmp_path, top_k=10)
    baseline = []
    for _ in range(5):
        started = time.perf_counter()
        search_skills("editorial transition pacing", root=tmp_path, top_k=10)
        baseline.append(time.perf_counter() - started)
    baseline_ms = statistics.median(baseline) * 1000

    catalog_path.write_text(json.dumps({"schema_version": 1, "skills": entries}), encoding="utf-8")
    clear_index_cache()
    tracemalloc.start()
    result = search_skills("editorial transition pacing", root=tmp_path, top_k=10)
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    warm = []
    for _ in range(5):
        started = time.perf_counter()
        current = search_skills("editorial transition pacing", root=tmp_path, top_k=10)
        warm.append(time.perf_counter() - started)
        assert current == result
    warm_ms = statistics.median(warm) * 1000
    peak_mib = peak_bytes / (1024 * 1024)
    print("RETRIEVAL_20K_BENCHMARK " + json.dumps({
        "skills": 20_000, "warm_query_median_ms": round(warm_ms, 3),
        "baseline_5k_warm_median_ms": round(baseline_ms, 3),
        "scaling_ratio": round(warm_ms / max(baseline_ms, 0.001), 3),
        "peak_tracemalloc_mib": round(peak_mib, 2),
    }, sort_keys=True))
    assert len(result) == 10
    assert warm_ms < 100.0
    assert warm_ms <= max(5.0, baseline_ms * 4.0)
    assert peak_mib < 256.0
