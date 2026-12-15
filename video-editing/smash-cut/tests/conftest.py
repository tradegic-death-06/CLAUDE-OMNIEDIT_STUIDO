import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def shot(sid, start, end, **kw):
    return {"id": sid, "start": start, "end": end, **kw}


QUIET = dict(mood="calm", tone="serious", context="empty_room", emotion="calm", energy=1.2, brightness=0.2, visual_density=0.1,
             shot_scale="wide", framing="static", colour="cool", composition="sparse", sound_state="silence", loudness_db=-48,
             narrative_function="setup", intended_impact="anticipation", annotation_confidence=0.95)
LOUD = dict(mood="chaotic", tone="comic", context="crowded_party", emotion="surprise", energy=8.5, brightness=0.82, visual_density=0.91,
            shot_scale="close_up", framing="handheld", colour="warm", composition="dense", sound_state="music_and_crowd", loudness_db=-12,
            narrative_function="reversal", intended_impact="surprise", annotation_confidence=0.9)


@pytest.fixture
def pair():
    return {"project": "t", "shots": [shot("a", 0, 3.2, **QUIET), shot("b", 3.2, 4.4, **LOUD)]}


@pytest.fixture
def template():
    return json.loads((ROOT / "templates" / "smash-cut-analysis.json").read_text())


@pytest.fixture
def clone():
    return copy.deepcopy
