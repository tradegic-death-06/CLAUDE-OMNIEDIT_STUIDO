import json
from pathlib import Path

import pytest

from multicam_editing import InputError, analyze, default_profile, load_profile, validate_profile
from multicam_editing.profiles import WEIGHT_KEYS
from conftest import COMMON, angle, request, seg

CONFIG = Path(__file__).resolve().parents[1] / "config" / "multicam-profiles.json"


def codes(report):
    return [f["code"] for f in report["program"]["findings"]]


def two_person(extra_segments=None, speech=None, **kw):
    wide = angle("wide", shot_size="wide", subjects=["host", "guest"], **COMMON)
    host = angle("host", shot_size="close", subjects=["host"], look="right", **COMMON)
    guest = angle("guest", shot_size="close", subjects=["guest"], look="left", **COMMON)
    return request([wide, host, guest], extra_segments, speech, **kw)


def test_late_speaker_change_is_measured_and_reported():
    speech = [{"start": 0, "end": 5, "speaker_id": "host"}, {"start": 5, "end": 12, "speaker_id": "guest"}]
    report = analyze(two_person([seg("a", "host", 0, 7), seg("b", "guest", 7, 12)], speech))
    event = report["program"]["speaker_events"][1]
    assert event == {"time": 5.0, "speaker": "guest", "shown": True, "lag_s": 2.0}
    assert "speaker_change_late" in codes(report)
    assert report["summary"]["speaker_turns"] == 2 and report["summary"]["speaker_turns_late"] == 1


def test_cutting_before_the_speaker_starts_counts_as_zero_lag():
    speech = [{"start": 0, "end": 5, "speaker_id": "host"}, {"start": 5, "end": 12, "speaker_id": "guest"}]
    report = analyze(two_person([seg("a", "host", 0, 4.8), seg("b", "guest", 4.8, 12)], speech))
    assert report["program"]["speaker_events"][1]["lag_s"] == 0.0
    assert "speaker_change_late" not in codes(report)


def test_a_wide_that_contains_the_speaker_counts_as_showing_them():
    speech = [{"start": 0, "end": 6, "speaker_id": "guest"}]
    report = analyze(two_person([seg("a", "wide", 0, 3), seg("b", "host", 3, 6)], speech))
    assert report["program"]["speaker_events"][0]["lag_s"] == 0.0


def test_speaker_never_shown_is_a_warning():
    speech = [{"start": 0, "end": 6, "speaker_id": "guest"}]
    report = analyze(two_person([seg("a", "host", 0, 3), seg("b", "host", 3, 6)], speech))
    assert "speaker_never_shown" in codes(report) and report["summary"]["speaker_turns_missed"] == 1


def test_short_interjections_are_not_turns():
    speech = [{"start": 0, "end": 5, "speaker_id": "host"}, {"start": 5, "end": 5.4, "speaker_id": "guest"},
              {"start": 5.4, "end": 9, "speaker_id": "host"}]
    report = analyze(two_person([seg("a", "host", 0, 5), seg("b", "wide", 5, 9)], speech))
    assert [e["speaker"] for e in report["program"]["speaker_events"]] == ["host"]


def test_ping_pong_run_is_flagged_once():
    segs = [seg(f"s{i}", "host" if i % 2 == 0 else "guest", i * 1.5, i * 1.5 + 1.5) for i in range(8)]
    report = analyze(two_person(segs))
    assert codes(report).count("ping_pong") == 1
    finding = next(f for f in report["program"]["findings"] if f["code"] == "ping_pong")
    assert finding["first"] == "s0" and finding["last"] == "s7"


def test_slow_alternation_is_not_ping_pong():
    segs = [seg(f"s{i}", "host" if i % 2 == 0 else "guest", i * 4, i * 4 + 4) for i in range(8)]
    assert "ping_pong" not in codes(analyze(two_person(segs)))


def test_angle_overuse_unused_angle_and_long_hold():
    segs = [seg("a", "host", 0, 40), seg("b", "wide", 40, 44), seg("c", "host", 44, 84), seg("d", "wide", 84, 88)]
    report = analyze(two_person(segs))
    found = codes(report)
    assert found.count("angle_overuse") == 1 and "unused_angle" in found and found.count("long_hold") == 2
    assert report["program"]["angle_usage"]["host"]["share"] == pytest.approx(80 / 88, abs=1e-3)
    assert report["program"]["angle_usage"]["guest"]["segments"] == 0


def test_drift_finding_grows_with_distance_from_the_reference():
    drifting = angle("far", shot_size="close", subjects=["host"], sync={"method": "waveform", "drift_ppm": 100.0},
                     **{k: v for k, v in COMMON.items() if k != "sync"})
    steady = angle("near", shot_size="wide", subjects=["host"], **COMMON)
    report = analyze(request([steady, drifting], [seg("a", "near", 0, 5), seg("b", "far", 5, 3600)]))
    finding = next(f for f in report["program"]["findings"] if f["code"] == "sync_drift")
    assert finding["angle"] == "far" and finding["severity"] == "warning"
    assert finding["error_ms"] == pytest.approx(20 + 360)
    assert report["transitions"][0]["verdict"] == "reject"  # 380 ms at the end of the segment


def test_first_segment_outside_available_footage_is_reported():
    late = angle("late", shot_size="close", subjects=["host"], available=[{"start": 10, "end": 60}], **COMMON)
    wide = angle("wide", shot_size="wide", subjects=["host"], **COMMON)
    report = analyze(request([late, wide], [seg("a", "late", 0, 5), seg("b", "wide", 5, 9)]))
    assert "first_segment_unavailable" in codes(report)


def test_no_wide_reset_over_a_long_stretch():
    segs = [seg("a", "wide", 0, 3), seg("b", "host", 3, 60), seg("c", "guest", 60, 130), seg("d", "wide", 130, 133)]
    report = analyze(two_person(segs))
    assert "no_wide_reset" in codes(report)
    short = [seg("a", "wide", 0, 3), seg("b", "host", 3, 30), seg("c", "wide", 30, 33)]
    assert "no_wide_reset" not in codes(analyze(two_person(short)))


def test_unstable_programme_is_flagged_when_many_cuts_need_treatment():
    bad = [angle("a", shot_size="close", subjects=["x"], axis_side="A"),
           angle("b", shot_size="close", subjects=["y"], axis_side="B")]
    segs = [seg(f"s{i}", "ab"[i % 2], i * 4, i * 4 + 4) for i in range(6)]
    report = analyze(request(bad, segs))
    assert "programme_unstable" in codes(report)


def test_default_profile_is_valid_and_independent():
    a, b = default_profile(), default_profile()
    a["weights"]["axis"] = 0
    assert b["weights"]["axis"] == 0.12 and set(a["weights"]) == set(WEIGHT_KEYS)
    assert validate_profile(None) == b
    assert abs(sum(b["weights"].values()) - 1.0) < 1e-9


def test_bundled_default_profile_equals_builtin_default():
    assert load_profile(CONFIG, "interview_panel") == default_profile()


@pytest.mark.parametrize("name", ["interview_panel", "live_music", "lecture_event"])
def test_every_bundled_profile_loads_and_runs(name, make):
    profile = load_profile(CONFIG, name)
    assert profile["name"] == name and analyze(make(), profile)["profile"] == name


def test_live_music_tolerates_shorter_holds_than_lecture():
    music, lecture = (load_profile(CONFIG, n) for n in ("live_music", "lecture_event"))
    assert music["hold"]["min_hold_s"] < lecture["hold"]["min_hold_s"]


@pytest.mark.parametrize("bad,fragment", [
    ({"nope": 1}, "unknown keys"),
    ({"thresholds": {"clean_below": 60}}, "clean_below < treat_at"),
    ({"thresholds": {"typo": 1}}, "unknown keys"),
    ({"sync": {"tolerance_ms": 500}}, "must not exceed"),
    ({"sync": {"tolerance_ms": True}}, "finite number"),
    ({"hold": {"min_hold_s": 0}}, "min_hold_s"),
    ({"speaker": {"reaction_s": 7}}, "must not exceed"),
    ({"angle": {"angle_rule_deg": 0}}, "angle_rule_deg"),
    ({"weights": {"sync": 1}}, "exactly"),
    ({"weights": {k: 0 for k in WEIGHT_KEYS}}, "sum to more than 0"),
    ({"sync": 5}, "must be an object"),
    ({"name": ""}, "non-empty text"),
])
def test_invalid_profiles_are_rejected(bad, fragment):
    with pytest.raises(InputError, match=fragment):
        validate_profile(bad)


def test_profile_must_be_an_object_and_unknown_catalogue_name_fails(tmp_path):
    with pytest.raises(InputError, match="must be an object"):
        validate_profile([])
    with pytest.raises(InputError, match="not found"):
        load_profile(CONFIG, "nope")
    with pytest.raises(InputError, match="cannot read"):
        load_profile(tmp_path / "missing.json", "x")


def test_partial_profile_merges_over_defaults():
    merged = validate_profile({"hold": {"min_hold_s": 3}})
    assert merged["hold"]["min_hold_s"] == 3 and merged["hold"]["max_hold_s"] == 30.0
    assert merged["weights"] == default_profile()["weights"]


def test_catalogue_file_is_plain_json():
    assert "profiles" in json.loads(CONFIG.read_text(encoding="utf-8"))
