from __future__ import annotations

import json
from pathlib import Path

import pytest

from omniedit_brain.retrieval import search_skills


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
