from pathlib import Path

def test_scaffold_has_skill_doc():
    assert Path(__file__).parents[1].joinpath('SKILL.md').is_file()
