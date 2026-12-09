"""Shared builders for jump-cut tests."""
import copy

import pytest

FRAME = {"fps": 25, "width": 1920, "height": 1080}


def segment(sid, start, end, *, source_in=None, source_out=None, source="a.mp4", setup=None,
            subject=(0.5, 0.42, 0.62), angle=None, head=None, tail=None, motion=None,
            cover=None, applied=None, resolution=None, confidence=None):
    """Build one segment dict; source range defaults to a gap-free continuation of nothing."""
    seg = {"id": sid, "start": start, "end": end, "source_id": source}
    if source_in is not None:
        seg["source_in"] = source_in
        seg["source_out"] = source_out if source_out is not None else source_in + (end - start)
    if setup:
        seg["setup_id"] = setup
    if subject:
        seg["subject"] = {"cx": subject[0], "cy": subject[1], "height": subject[2]}
    if angle is not None:
        seg["camera_angle_deg"] = angle
    if head or tail:
        seg["audio"] = {k: v for k, v in (("head", head), ("tail", tail)) if v}
    if motion:
        seg["motion"] = motion
    if cover:
        seg["cover_before"] = cover
    if applied:
        seg["applied_scale"] = applied
    if resolution:
        seg["source_resolution"] = resolution
    if confidence is not None:
        seg["annotation_confidence"] = confidence
    return seg


def request(*segments, intent="tighten", frame=FRAME):
    return {"project": "t", "intent": intent, "frame": dict(frame), "segments": list(segments)}


@pytest.fixture
def clean_pair():
    """Two segments from one setup with a clean, reframed, well-paused cut."""
    a = segment("a", 0, 5, source_in=10, source_out=15, subject=(0.5, 0.42, 0.60),
                tail={"level_db": -22, "room_tone_db": -58, "state": "pause", "silence_s": 0.12},
                motion={"head": "still", "tail": "still"})
    b = segment("b", 5, 9, source_in=16, source_out=20, subject=(0.5, 0.42, 0.72),
                head={"level_db": -22, "room_tone_db": -58, "state": "pause", "silence_s": 0.12},
                motion={"head": "still", "tail": "still"})
    return request(a, b)


@pytest.fixture
def pair_factory(clean_pair):
    def make():
        return copy.deepcopy(clean_pair)
    return make
