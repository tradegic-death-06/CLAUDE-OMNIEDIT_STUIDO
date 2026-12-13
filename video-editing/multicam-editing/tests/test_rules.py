import pytest

from multicam_editing import default_profile, rules
from conftest import angle

P = default_profile()


def a(**f):
    subjects = f.pop("subjects", ["host"])
    return angle("x", subjects=subjects, primary_subject=subjects[0], **f)


def test_ramp_edges_and_degenerate_range():
    assert rules.ramp(1, 2, 4) == 0 and rules.ramp(4, 2, 4) == 1 and rules.ramp(3, 2, 4) == 0.5
    assert rules.ramp(2.1, 2, 2) == 1.0 and rules.ramp(2, 2, 2) == 0.0


def test_sync_error_adds_uncertainty_and_drift_at_the_far_end_of_the_segment():
    ang = a(sync={"method": "waveform", "drift_ppm": 100.0, "reference_time_s": 0.0})
    assert rules.sync_error_ms(ang, 3590, 3600, P) == pytest.approx(20 + 360)
    assert rules.sync_error_ms(a(sync={"method": "timecode", "drift_ppm": 0.0, "reference_time_s": 0.0}), 0, 1, P) == 10
    explicit = a(sync={"method": "manual", "uncertainty_ms": 5, "drift_ppm": 0.0, "reference_time_s": 0.0})
    assert rules.sync_error_ms(explicit, 0, 1, P) == 5
    assert rules.sync_error_ms(a(), 0, 1, P) is None


def test_drift_is_measured_from_a_reference_after_the_segment_too():
    ang = a(sync={"method": "timecode", "drift_ppm": 1000.0, "reference_time_s": 100.0})
    assert rules.sync_error_ms(ang, 0, 10, P) == pytest.approx(10 + 100)


def test_sync_ramps_between_tolerance_and_saturation_and_is_looser_on_wides():
    seg = {"start": 0, "end": 4}
    close = a(shot_size="close", sync={"method": "manual", "drift_ppm": 0.0, "reference_time_s": 0.0})
    assert rules.sync(seg, close, P)[0] == pytest.approx((80 - 40) / (125 - 40))
    wide = a(shot_size="wide", sync={"method": "manual", "drift_ppm": 0.0, "reference_time_s": 0.0})
    assert rules.sync(seg, wide, P)[0] == 0.0
    assert rules.sync(seg, a(), P)[0] is None


def test_speaker_off_time_handles_overlap_slice_by_slice():
    speech = [{"start": 0, "end": 6, "speaker_id": "host"}, {"start": 3, "end": 9, "speaker_id": "guest"}]
    assert rules.speaker_off_time(0, 10, ["host"], speech) == (3.0, 9.0)
    assert rules.speaker_off_time(0, 10, ["guest"], speech) == (3.0, 9.0)
    assert rules.speaker_off_time(0, 10, [], speech) == (9.0, 9.0)
    assert rules.speaker_off_time(0, 10, ["host", "guest"], speech) == (0.0, 9.0)
    assert rules.speaker_off_time(20, 30, ["host"], speech) == (0.0, 0.0)


def test_speaker_off_time_clips_to_the_segment():
    speech = [{"start": 0, "end": 100, "speaker_id": "guest"}]
    assert rules.speaker_off_time(10, 14, ["host"], speech) == (4.0, 4.0)


@pytest.mark.parametrize("off,expected", [(2.5, 0.0), (5.25, 0.5), (8.0, 1.0), (30.0, 1.0)])
def test_speaker_match_ramp(off, expected):
    speech = [{"start": 0, "end": off, "speaker_id": "guest"}]
    value, measures = rules.speaker_match({"start": 0, "end": 40, "covers": []}, a(), speech, P)
    assert value == pytest.approx(expected) and measures["off_speaker_s"] == pytest.approx(off)


def test_declared_reaction_raises_the_allowance():
    speech = [{"start": 0, "end": 5.25, "speaker_id": "guest"}]
    plain = rules.speaker_match({"start": 0, "end": 9, "covers": []}, a(), speech, P)[0]
    declared = rules.speaker_match({"start": 0, "end": 9, "covers": ["reaction"]}, a(), speech, P)[0]
    assert plain == pytest.approx(0.5) and declared == 0.0


def test_speaker_match_unknown_without_speech_and_zero_in_silence():
    assert rules.speaker_match({"start": 0, "end": 4, "covers": []}, a(), None, P)[0] is None
    assert rules.speaker_match({"start": 0, "end": 4, "covers": []}, a(), [], P)[0] == 0.0


@pytest.mark.parametrize("da,db,sa,sb,expected", [
    (0, 15, "close", "close", 0.5), (0, 15, "close", "medium_close", 0.25),
    (0, 15, "close", "medium", 0.0), (0, 40, "close", "close", 0.0),
    (350, 10, "close", "close", 1 / 3), (0, 0, "wide", "wide", 1.0), (0, 180, "close", "close", 0.0)])
def test_angle_rule(da, db, sa, sb, expected):
    value, _ = rules.angle_rule(a(camera_angle_deg=da, shot_size=sa), a(camera_angle_deg=db, shot_size=sb), P)
    assert value == pytest.approx(expected)


def test_angle_rule_not_applicable_to_different_subjects_and_unknown_when_unmeasured():
    guest = a(subjects=["guest"], camera_angle_deg=0, shot_size="close")
    assert rules.angle_rule(a(camera_angle_deg=0, shot_size="close"), guest, P)[0] == rules.NA
    assert rules.angle_rule(a(camera_angle_deg=0), a(camera_angle_deg=10, shot_size="close"), P)[0] is None
    assert rules.angle_rule(angle("n", subjects=[]), angle("m", subjects=[]), P)[0] == rules.NA


@pytest.mark.parametrize("sa,sb,expected", [("A", "B", 1.0), ("B", "A", 1.0), ("A", "A", 0.0),
                                            ("A", "N", 0.0), ("N", "B", 0.0)])
def test_axis(sa, sb, expected):
    assert rules.axis(a(axis_side=sa), a(axis_side=sb))[0] == expected


def test_axis_unknown_when_a_side_is_missing():
    assert rules.axis(a(axis_side="A"), a())[0] is None


def test_eyeline_cases():
    host = a(subjects=["host"], shot_size="close", look="right")
    guest = lambda look: a(subjects=["guest"], shot_size="close", look=look)  # noqa: E731
    assert rules.eyeline(host, guest("right"))[0] == 1.0
    assert rules.eyeline(host, guest("left"))[0] == 0.0
    assert rules.eyeline(host, guest("camera"))[0] == 0.0
    assert rules.eyeline(host, a(subjects=["host"], shot_size="close", look="left"))[0] == rules.NA
    assert rules.eyeline(host, a(subjects=["guest"], shot_size="wide", look="left"))[0] == rules.NA
    assert rules.eyeline(host, a(subjects=["guest"], shot_size="close"))[0] is None


@pytest.mark.parametrize("duration,expected", [(1.5, 0.0), (3.0, 0.0), (0.51, 1.0), (0.2, 1.0), (1.0, 0.5051)])
def test_hold(duration, expected):
    assert rules.hold({"duration": duration}, P)[0] == pytest.approx(expected, abs=1e-3)


def test_color_takes_the_worst_of_temperature_exposure_and_colour_space():
    base = {"temp_k": 5600, "exposure_ev": 0.0, "color_space": "rec709"}
    same = a(color=dict(base))
    assert rules.color(same, a(color=dict(base)), P)[0] == 0.0
    assert rules.color(same, a(color=dict(base, temp_k=5000)), P)[0] == pytest.approx((600 - 150) / 650)
    assert rules.color(same, a(color=dict(base, exposure_ev=0.65)), P)[0] == pytest.approx(0.5)
    assert rules.color(same, a(color=dict(base, color_space="log")), P)[0] == 1.0
    assert rules.color(same, a(), P)[0] is None
    assert rules.color(a(color={"temp_k": 5600}), a(color={"exposure_ev": 1.0}), P)[0] is None


def test_audio_source_mismatch_tone_step_and_unknown():
    mix = {"source_id": "mix", "room_tone_db": -50}
    ang = lambda **audio_: a(audio=audio_)  # noqa: E731
    assert rules.audio({}, {}, a(audio=mix), a(audio=dict(mix)), P)[0] == 0.0
    assert rules.audio({}, {}, a(audio=mix), ang(source_id="cam"), P)[0] == 0.7
    assert rules.audio({}, {}, ang(room_tone_db=-50), ang(room_tone_db=-38), P)[0] == 1.0
    assert rules.audio({}, {}, ang(room_tone_db=-50), ang(room_tone_db=-56), P)[0] == pytest.approx(0.5)
    assert rules.audio({}, {}, a(), a(), P)[0] is None


def test_segment_audio_source_overrides_the_angle_default():
    mix = a(audio={"source_id": "mix"})
    assert rules.audio({"audio_source": "boom"}, {"audio_source": "boom"}, mix, mix, P)[0] == 0.0
    assert rules.audio({"audio_source": "boom"}, {}, mix, mix, P)[0] == 0.7


def test_availability():
    ang = a(available=[(0.0, 14.0)])
    seg = lambda s, e: {"start": s, "end": e, "duration": e - s}  # noqa: E731
    assert rules.availability(seg(2, 10), ang, P, 25)[0] == 0.0
    assert rules.availability(seg(10, 20), ang, P, 25)[0] == 1.0
    value, measures = rules.availability(seg(10, 14.2), ang, P, 25)
    assert measures["uncovered_s"] == pytest.approx(0.2) and value == pytest.approx((0.2 - 0.02) / 0.48)
    assert rules.availability(seg(10, 20), a(), P, 25)[0] is None


def test_availability_across_two_ranges_counts_only_the_gap():
    ang = a(available=[(0.0, 5.0), (7.0, 20.0)])
    value, measures = rules.availability({"start": 4, "end": 8, "duration": 4}, ang, P, 25)
    assert measures["uncovered_s"] == pytest.approx(2.0) and value == 1.0
