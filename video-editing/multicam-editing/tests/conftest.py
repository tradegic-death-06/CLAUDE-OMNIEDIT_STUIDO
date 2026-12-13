"""Shared builders for multicam-editing tests."""
import copy

import pytest

FRAME = {"fps": 25, "width": 1920, "height": 1080}


def angle(aid, **fields):
    """Build one angle dict; ``fields`` are merged in as given."""
    data = {"id": aid}
    data.update(fields)
    return data


def seg(sid, aid, start, end, **fields):
    data = {"id": sid, "angle": aid, "start": start, "end": end}
    data.update(fields)
    return data


def request(angles, segments, speech=None, intent="conversation", frame=FRAME):
    data = {"project": "t", "intent": intent, "frame": dict(frame), "angles": list(angles),
            "segments": list(segments)}
    if speech is not None:
        data["speech"] = speech
    return data


COMMON = {"axis_side": "A", "color": {"temp_k": 5600, "exposure_ev": 0.0, "color_space": "rec709"},
          "audio": {"source_id": "mix", "room_tone_db": -50}, "sync": {"method": "timecode"}}


@pytest.fixture
def clean_request():
    """A wide and a host close-up that match in side, colour, audio and sync."""
    wide = angle("wide", shot_size="wide", subjects=["host", "guest"], camera_angle_deg=0, **COMMON)
    host = angle("host", shot_size="close", subjects=["host"], camera_angle_deg=40, look="right", **COMMON)
    return request([wide, host], [seg("s1", "wide", 0, 4), seg("s2", "host", 4, 8)],
                   speech=[{"start": 0, "end": 8, "speaker_id": "host"}])


@pytest.fixture
def make(clean_request):
    def build():
        return copy.deepcopy(clean_request)
    return build
