import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture
def template():
    return json.loads((ROOT / "templates" / "match-cut-analysis.json").read_text())


@pytest.fixture
def pair():
    """Two shots with matching circular graphics, colours, centre, scale and action."""
    def build():
        base = {"shape_tags": ["circle"], "center": [0.5, 0.5], "scale": 0.3, "dominant_colours": ["#D98B35", "#172A44"],
                "action_phase": 0.5, "motion_vector": [1, 0], "subject_ids": ["wheel"], "framing": "close_up"}
        return {"title": "t", "shots": [{"id": "a", "time_seconds": 0, "features": copy.deepcopy(base)},
                                        {"id": "b", "time_seconds": 3, "features": copy.deepcopy(base)}]}
    return build
