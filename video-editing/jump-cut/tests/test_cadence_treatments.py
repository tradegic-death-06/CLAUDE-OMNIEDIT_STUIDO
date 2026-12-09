import pytest

from conftest import request, segment
from jump_cut import analyze

STILL = {"head": "still", "tail": "still"}


def run_of(heights, durations=None, cx=None, gap=0.5):
    """Same-setup segments whose subject heights follow ``heights``."""
    durations = durations or [4.0] * len(heights)
    segs, t, src = [], 0.0, 0.0
    for i, (h, d) in enumerate(zip(heights, durations)):
        src += gap
        segs.append(segment(f"s{i}", t, t + d, source_in=src, source_out=src + d,
                            subject=(cx[i] if cx else 0.5, 0.42, h), setup="A"))
        t += d
        src += d
    return request(*segs)


def codes(report):
    return {f["code"] for f in report["cadence"]["findings"]}


def test_same_framing_run_longer_than_limit_is_flagged():
    r = analyze(run_of([0.6] * 6, [3.0, 4.5, 2.5, 5.5, 3.5, 4.0]))
    assert "unvaried_jump_run" in codes(r)


def test_a_run_at_the_limit_is_not_flagged():
    r = analyze(run_of([0.6, 0.6, 0.6, 0.6], [3.0, 4.5, 2.5, 5.5]))  # 3 unvaried cuts = limit
    assert "unvaried_jump_run" not in codes(r)


def test_varied_framing_is_not_flagged():
    r = analyze(run_of([0.6, 0.72, 0.6, 0.75, 0.6, 0.8], [3.0, 4.5, 2.5, 5.5, 3.5, 4.0]))
    assert "unvaried_jump_run" not in codes(r)


def test_cutaway_cover_breaks_an_unvaried_run():
    data = run_of([0.6] * 6, [3.0, 4.5, 2.5, 5.5, 3.5, 4.0])
    data["segments"][2]["cover_before"] = ["cutaway"]
    assert "unvaried_jump_run" not in codes(analyze(data))


def test_strict_in_out_alternation_is_flagged():
    r = analyze(run_of([0.6, 0.72, 0.6, 0.72, 0.6, 0.72], [3.0, 4.5, 2.5, 5.5, 3.5, 4.0]))
    assert "mechanical_alternation" in codes(r)


def test_even_segment_lengths_read_as_metronomic():
    r = analyze(run_of([0.6, 0.72, 0.6, 0.8, 0.6], [4.0, 4.1, 3.9, 4.0, 4.05]))
    assert "metronomic_rhythm" in codes(r)
    assert r["cadence"]["duration_variation"] < 0.15


def test_metronome_check_needs_five_segments():
    r = analyze(run_of([0.6, 0.72, 0.6, 0.8], [4.0, 4.1, 3.9, 4.0]))
    assert "metronomic_rhythm" not in codes(r) and r["cadence"]["duration_variation"] is None


def test_very_short_segments_and_high_rate_are_flagged():
    r = analyze(run_of([0.6, 0.72] * 4, [0.5] * 8, gap=0.2))
    assert {"segments_too_short", "cut_rate_high"} <= codes(r)
    assert r["cadence"]["cuts_per_minute"] == pytest.approx(7 / (4.0 / 60), abs=0.1)


def test_cadence_statistics_are_reported():
    r = analyze(run_of([0.6, 0.72, 0.6], [2.0, 4.0, 6.0]))
    c = r["cadence"]
    assert c["shortest_segment_s"] == 2.0 and c["longest_segment_s"] == 6.0
    assert c["mean_segment_s"] == pytest.approx(4.0) and c["span_s"] == pytest.approx(12.0)


# ---- treatments --------------------------------------------------------------

def types(t):
    return [x["type"] for x in t["treatments"]]


def test_treatments_are_ordered_by_priority(pair_factory):
    d = pair_factory()
    d["segments"][1]["audio"]["head"] = {"state": "mid_word", "level_db": -22, "room_tone_db": -45}
    d["segments"][1]["subject"].update(cx=0.5225, height=0.60)
    t = analyze(d)["transitions"][0]
    order = [x["priority"] for x in t["treatments"]]
    assert order == sorted(order) and types(t)[0] == "move_cut_to_word_edge"


def test_clean_cuts_get_no_treatments(pair_factory):
    assert analyze(pair_factory())["transitions"][0]["treatments"] == []


def test_covered_cuts_do_not_get_a_punch_in_suggestion(pair_factory):
    d = pair_factory()
    d["segments"][1]["subject"].update(cx=0.5225, height=0.60)
    d["segments"][1]["cover_before"] = ["overlay"]
    assert "punch_in" not in types(analyze(d)["transitions"][0])


def test_audio_lead_bridge_is_offered_for_a_visual_pop_with_clean_speech_edges(pair_factory):
    d = pair_factory()
    d["segments"][1]["subject"].update(cx=0.5225, height=0.60)
    t = analyze(d)["transitions"][0]
    bridge = next(x for x in t["treatments"] if x["type"] == "audio_lead_bridge")
    assert bridge["parameters"]["lead_ms"] == 150 and bridge["parameters"]["lead_frames"] == 4


def test_declared_audio_bridge_suppresses_the_bridge_suggestion(pair_factory):
    d = pair_factory()
    d["segments"][1]["subject"].update(cx=0.5225, height=0.60)
    d["segments"][1]["cover_before"] = ["audio_bridge"]
    assert "audio_lead_bridge" not in types(analyze(d)["transitions"][0])


def test_two_camera_cut_gets_an_angle_suggestion_not_a_punch_in(pair_factory):
    d = pair_factory()
    d["segments"][0]["setup_id"], d["segments"][1]["setup_id"] = "A", "B"
    d["segments"][0]["camera_angle_deg"], d["segments"][1]["camera_angle_deg"] = 0, 8
    d["segments"][1]["subject"]["height"] = 0.60
    names = types(analyze(d)["transitions"][0])
    assert "change_camera_angle_or_size" in names and "punch_in" not in names


def test_punch_in_that_would_upscale_the_source_is_marked(pair_factory):
    d = pair_factory()
    d["segments"][1]["subject"].update(cx=0.5225, height=0.60)
    for s in d["segments"]:
        s["source_resolution"] = {"width": 1920, "height": 1080}
    plan = next(x for x in analyze(d)["transitions"][0]["treatments"] if x["type"] == "punch_in")
    assert plan["parameters"]["upscales_source"] is True
