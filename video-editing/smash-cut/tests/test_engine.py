import copy

import pytest

from conftest import LOUD, QUIET, shot
from scripts.smash_cut_engine import analyze, analyze_transition, markdown_report
from scripts.validation import validate


def codes(t): return [d["code"] for d in t["diagnostics"]]


def test_template_is_a_strong_candidate(template):
    t = analyze(template)["transitions"][0]
    assert t["verdict"] == "strong_candidate" and t["score"] > 80 and 0 <= t["confidence"] <= 1


def test_missing_components_renormalise_score_not_drag_it_down(pair, clone):
    full = analyze(pair)["transitions"][0]
    d = clone(pair)
    for s in d["shots"]:
        for k in ("mood", "tone", "context", "emotion", "narrative_function", "intended_impact", "energy"):
            s.pop(k)
    sparse = analyze(d)["transitions"][0]
    assert sparse["components"]["tonal"] is None and sparse["components"]["emotion"] is None
    assert sparse["score"] > 70           # old code divided by all weights and would collapse this
    assert sparse["coverage"] < full["coverage"] and sparse["confidence"] < full["confidence"]


def test_no_annotations_is_insufficient_not_zero_contrast():
    t = analyze({"shots": [shot("a", 0, 2), shot("b", 2, 4)]})["transitions"][0]
    assert t["verdict"] == "insufficient_annotation" and "LOW_ANNOTATION_CONFIDENCE" in codes(t)
    assert t["coverage"] < 0.25


def test_audio_optional(pair, clone):
    d = clone(pair)
    for s in d["shots"]:
        s.pop("sound_state"); s.pop("loudness_db")
    t = analyze(d)["transitions"][0]
    assert t["components"]["audio"] is None and t["score"] > 0


def test_silence_reasons_and_loudness_delta(pair):
    t = analyze(pair)["transitions"][0]
    assert "silence_to_sound" in t["reasons"] and t["audio_loudness_delta_db"] == 36
    assert any("room tone" in x for x in t["treatments"])


def test_reverse_silence(pair, clone):
    d = clone(pair); d["shots"][0]["sound_state"] = "music"; d["shots"][1]["sound_state"] = "silence"
    assert "sound_to_silence" in analyze(d)["transitions"][0]["reasons"]


def test_recommendation_follows_profile_threshold(pair):
    a, b = validate(pair)
    low = analyze_transition(a, b, {"smash_cut_threshold": 20})
    high = analyze_transition(a, b, {"smash_cut_threshold": 99})
    assert low["verdict"] == "strong_candidate" and "Strong" in low["recommendation"]
    assert high["verdict"] == "moderate_candidate" and "threshold 99" in high["recommendation"]


def test_diffuse_contrast_flagged():
    a = shot("a", 0, 3, mood="calm", tone="plain", brightness=0.5, loudness_db=-20)
    b = shot("b", 3, 6, mood="calm", tone="plain", brightness=0.6, loudness_db=-21)
    t = analyze({"shots": [a, b]}, {"smash_cut_threshold": 1})["transitions"][0]
    assert t["verdict"] == "strong_candidate" and "DIFFUSE_CONTRAST" in codes(t)
    assert any("one dimension" in x for x in t["treatments"])


def test_setup_and_payoff_diagnostics(pair, clone):
    d = clone(pair); d["shots"][0]["end"] = 0.8; d["shots"][1]["start"] = 0.8; d["shots"][1]["end"] = 1.0
    t = analyze(d)["transitions"][0]
    assert {"SHORT_SETUP", "SHORT_PAYOFF"} <= set(codes(t))
    assert any("expectation" in x for x in t["treatments"])


def test_gap_between_shots_warned(pair, clone):
    d = clone(pair); d["shots"][1]["start"] = 4.0; d["shots"][1]["end"] = 5.0
    t = analyze(d)["transitions"][0]
    assert t["gap_before_seconds"] == 0.8 and "GAP_BETWEEN_SHOTS" in codes(t) and t["cut_time"] == 3.2


def test_loudness_shock_uses_profile_limit(pair):
    assert "LOUDNESS_SHOCK" in codes(analyze(pair, {"loudness_shock_lu": 12})["transitions"][0])
    assert "LOUDNESS_SHOCK" not in codes(analyze(pair, {"loudness_shock_lu": 50})["transitions"][0])


def test_frame_rate_snaps_timing(pair, clone):
    d = clone(pair); d["frame_rate"] = 25
    opts = analyze(d)["transitions"][0]["timing_options"]
    assert all("frame" in o for o in opts) and opts[0]["cut_time"] * 25 == pytest.approx(round(opts[0]["cut_time"] * 25))


def test_bad_frame_rate(pair, clone):
    d = clone(pair); d["frame_rate"] = 0
    with pytest.raises(Exception):
        analyze(d)


def test_dominant_component_and_ranking(pair):
    r = analyze({"shots": [pair["shots"][0], pair["shots"][1], shot("c", 4.4, 8, **QUIET)]})
    assert r["ranking"] == sorted(r["ranking"], key=lambda x: (-x["score"], x["cut_time"]))
    assert r["transitions"][0]["dominant_component"] in {"tonal", "audio", "visual", "pacing", "emotion", "narrative"}


def test_sequence_overuse_and_close_cuts():
    shots, t = [], 0.0
    for i in range(12):   # 24 s: the overuse guard needs at least 20 s of material
        kw = QUIET if i % 2 == 0 else LOUD
        shots.append(shot(f"s{i}", t, t + 2, **kw)); t += 2
    r = analyze({"shots": shots}, {"min_strong_gap_seconds": 8, "max_strong_per_minute": 2})
    f = {x["code"] for x in r["findings"]}
    assert {"smash_cut_overuse", "strong_cuts_close"} <= f


def test_same_driver_repeated_requires_adjacent_strong_cuts():
    shots, t = [], 0.0
    for i in range(5):
        shots.append(shot(f"s{i}", t, t + 4, **(QUIET if i % 2 == 0 else LOUD))); t += 4
    r = analyze({"shots": shots}, {"max_strong_per_minute": 100, "min_strong_gap_seconds": 0})
    assert "same_driver_repeated" in {x["code"] for x in r["findings"]}


def test_no_strong_and_low_coverage_findings():
    r = analyze({"shots": [shot(f"s{i}", i, i + 1) for i in range(4)]})
    assert {"no_strong_candidate", "low_annotation_coverage"} <= {f["code"] for f in r["findings"]}


def test_report_is_deterministic_and_input_not_mutated(pair):
    before = copy.deepcopy(pair)
    assert analyze(pair) == analyze(pair) and pair == before


def test_markdown_contains_key_sections(pair):
    md = markdown_report(analyze(pair))
    for part in ("# Smash-cut analysis", "## Summary", "Timing alternatives", "Treatment:", "## Limitations", "Components:"):
        assert part in md


def test_markdown_shows_none_components_as_na():
    md = markdown_report(analyze({"shots": [shot("a", 0, 2, mood="x"), shot("b", 2, 4, mood="y")]}))
    assert "n/a" in md
