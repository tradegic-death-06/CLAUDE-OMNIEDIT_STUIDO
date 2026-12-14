import copy
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def seg(**kw):
    base = {"segment_id": "S1", "start": 0, "end": 12, "topic": "coffee harvesting", "need_type": "show_process",
            "subjects": ["workers"], "location": "farm"}
    base.update(kw)
    return base


def asset(**kw):
    base = {"asset_id": "B1", "description": "Workers harvesting coffee", "duration": 10, "subjects": ["workers"],
            "topics": ["coffee harvesting"], "actions": ["harvesting"], "purpose": ["action_coverage"],
            "shot_type": "medium", "location": "farm", "footage_kind": "actual", "verified_context": True,
            "technical_quality": 0.9, "rights": "cleared"}
    base.update(kw)
    return base


def project(segments=None, assets=None, profile="default", **extra):
    return {"project": {"title": "T", "profile": profile, **extra},
            "a_roll": segments if segments is not None else [seg()],
            "b_roll": assets if assets is not None else [asset()]}


@pytest.fixture
def example():
    return json.loads((ROOT / "examples" / "coffee_production.json").read_text())


@pytest.fixture
def claim_example():
    return json.loads((ROOT / "examples" / "unsupported_claim.json").read_text())


@pytest.fixture
def deep(example):
    return copy.deepcopy(example)
