"""Shared builders for continuity-editing tests."""
import copy

import pytest

FRAME = {"fps": 25, "width": 1920, "height": 1080}


def shot(sid, start, end, **fields):
    """Build one shot dict; ``fields`` are merged in as given."""
    data = {"id": sid, "start": start, "end": end, "scene_id": "s"}
    data.update(fields)
    return data


def request(*shots, intent="dialogue", frame=FRAME):
    return {"project": "t", "intent": intent, "frame": dict(frame), "shots": list(shots)}


@pytest.fixture
def clean_pair():
    """Two matching shots: same axis side, direction, light and sound."""
    common = {"axis_side": "A", "subject_id": "m", "lighting": {"color_temp_k": 5600, "exposure_ev": 0.0},
              "sound": {"room_tone_db": -50, "ambience_id": "room"}, "time_of_day": "noon"}
    a = shot("a", 0, 4, shot_size="wide", camera_angle_deg=0, screen_direction={"tail": "left"}, **common)
    b = shot("b", 4, 8, shot_size="medium", camera_angle_deg=40, screen_direction={"head": "left"}, **common)
    return request(a, b)


@pytest.fixture
def pair_factory(clean_pair):
    def make():
        return copy.deepcopy(clean_pair)
    return make
