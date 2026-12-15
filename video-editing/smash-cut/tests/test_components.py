import pytest

from conftest import LOUD, QUIET, shot
from scripts import components as c
from scripts.validation import validate_shot
from scripts.timing import cut_timing_options
from scripts.vocab import scale_index, token_distance


def S(sid="a", start=0, end=2, **kw):
    return validate_shot(shot(sid, start, end, **kw), 0)


def test_token_distance():
    assert token_distance("empty_room", "empty_room") == 0
    assert token_distance("empty_room", "empty_hall") == pytest.approx(2 / 3)
    assert token_distance("calm", "chaotic") == 1
    assert token_distance("x", "x") == 0


def test_scale_ordinal_and_aliases():
    assert scale_index("wide") < scale_index("close-up") and scale_index("CU") == scale_index("close_up")
    assert scale_index("oblique") is None


def test_missing_data_returns_none_not_zero():
    a, b = S(), S("b", 2, 4)
    for fn in (c.tonal, c.visual, c.emotion, c.narrative):
        assert fn(a, b)[0] is None
    assert c.audio(a, b)[0] is None
    assert c.pacing(a, b)[0] is not None  # durations are always measured


def test_tonal_graded():
    assert c.tonal(S(mood="empty hall"), S("b", 2, 4, mood="empty room"))[0] == pytest.approx(2 / 3, abs=1e-3)
    assert c.tonal(S(mood="calm"), S("b", 2, 4, mood="calm"))[0] == 0
    v, reasons, d = c.tonal(S(mood="calm", tone="dry"), S("b", 2, 4, mood="chaos", tone="dry"))
    assert v == 0.5 and reasons == ["tonal_mood_change"]


def test_visual_scale_step_is_graded():
    one = c.visual(S(shot_scale="wide"), S("b", 2, 4, shot_scale="medium_wide"))[0]
    full = c.visual(S(shot_scale="wide"), S("b", 2, 4, shot_scale="close_up"))[0]
    assert 0 < one < full == 1.0


def test_visual_single_large_difference_is_not_diluted():
    v, reasons, _ = c.visual(S(brightness=0.0, colour="red", framing="static"), S("b", 2, 4, brightness=0.9, colour="red", framing="static"))
    assert v > 0.5 and "brightness_discontinuity" in reasons


def test_visual_reasons_and_fields():
    v, reasons, d = c.visual(S(colour="cool", visual_density=0.1), S("b", 2, 4, colour="warm", visual_density=0.9))
    assert set(reasons) == {"visual_colour_change", "visual_density_discontinuity"} and d["fields"] == ["colour"]


def test_audio_silence_boundaries():
    v, r, _ = c.audio(S(sound_state="silence"), S("b", 2, 4, sound_state="music"))
    assert v == 0.85 and "silence_to_sound" in r
    v, r, _ = c.audio(S(sound_state="music"), S("b", 2, 4, sound_state="silence"))
    assert "sound_to_silence" in r
    assert c.audio(S(sound_state="silence"), S("b", 2, 4, sound_state="muted"))[0] == 0


def test_audio_state_tokens_partial():
    v, _, _ = c.audio(S(sound_state="music_and_crowd"), S("b", 2, 4, sound_state="music"))
    assert 0 < v < 0.65


def test_audio_loudness_signed_and_threshold():
    v, r, d = c.audio(S(loudness_db=-10), S("b", 2, 4, loudness_db=-34), shock_lu=12)
    assert d["loudness_delta_db"] == -24 and v == 1.0 and "large_loudness_delta" in r
    assert "large_loudness_delta" not in c.audio(S(loudness_db=-10), S("b", 2, 4, loudness_db=-18), shock_lu=12)[1]
    assert "large_loudness_delta" in c.audio(S(loudness_db=-10), S("b", 2, 4, loudness_db=-18), shock_lu=6)[1]


def test_audio_pause_and_intensity():
    v, r, _ = c.audio(S(), S("b", 2, 4, pause_before=1.0))
    assert v == 0.5 and "annotated_pause_before_incoming_shot" in r
    assert c.audio(S(audio_intensity=0), S("b", 2, 4, audio_intensity=5))[0] == 0.5


def test_pacing_log_ratio_symmetric():
    long_short = c.pacing(S(end=6), S("b", 6, 7))[0]
    short_long = c.pacing(S(end=1), S("b", 1, 7))[0]
    assert long_short == short_long == 1.0
    assert c.pacing(S(end=2), S("b", 2, 4))[0] == 0
    assert c.pacing(S(end=2, energy=1), S("b", 2, 4, energy=9))[0] == 0.8


def test_emotion_graded_by_affect_distance():
    calm_to_surprise = c.emotion(S(emotion="calm"), S("b", 2, 4, emotion="surprise"))[0]
    anger_to_fear = c.emotion(S(emotion="anger"), S("b", 2, 4, emotion="fear"))[0]
    same = c.emotion(S(emotion="joy"), S("b", 2, 4, emotion="joy"))
    assert calm_to_surprise > anger_to_fear > 0 and same[0] == 0 and same[1] == []


def test_narrative_rules():
    assert c.narrative(S(narrative_function="setup"), S("b", 2, 4, narrative_function="reversal"))[0] == 1.0
    assert c.narrative(S(narrative_function="setup"), S("b", 2, 4, narrative_function="beat"))[0] == 0.5
    assert c.narrative(S(narrative_function="setup"), S("b", 2, 4, narrative_function="setup"))[0] == 0.0
    v, r, _ = c.narrative(S(intended_impact="fear"), S("b", 2, 4, intended_impact="joy"))
    assert v == 0.5 and "intended_impact_shift" in r
    assert c.narrative(S(), S("b", 2, 4))[0] is None


def test_timing_options_snap_and_flag_handles():
    a, b = S(end=5), S("b", 5, 8)
    opts = cut_timing_options(a, b, (-0.5, -0.25, 0, 0.25, 0.5), fps=24)
    assert [o["cut_time"] for o in opts] == sorted(o["cut_time"] for o in opts)
    assert all(abs(o["cut_time"] * 24 - round(o["cut_time"] * 24)) < 1e-3 for o in opts)
    later = [o for o in opts if o["cut_time"] > 5]
    assert later and all(o["needs_handle"] for o in later) and not any(o["needs_handle"] for o in opts if o["cut_time"] <= 5)
    assert all("frame" in o for o in opts)


def test_timing_options_respect_limits():
    a, b = S(end=5), S("b", 5, 5.6)
    assert all(o["cut_time"] <= 5.6 - 0.25 + 1e-9 for o in cut_timing_options(a, b, (0.25, 0.5, 5), min_payoff=0.25))
    short = cut_timing_options(S(end=0.4), None, (-5, -1))
    assert [o["cut_time"] for o in short] == [0.4]
    with pytest.raises(ValueError):
        cut_timing_options(S(), None, (True,))


def test_audio_motif_and_rhythm_pattern_are_scored():
    v, r, _ = c.audio(S(audio_motif="strings"), S("b", 2, 4, audio_motif="brass stab"))
    assert v == 0.5 and "audio_motif_change" in r
    assert c.audio(S(audio_motif="strings"), S("b", 2, 4, audio_motif="strings"))[0] == 0.0
    same = c.pacing(S(end=2, rhythm_pattern="steady"), S("b", 2, 4, rhythm_pattern="steady"))[0]
    diff = c.pacing(S(end=2, rhythm_pattern="steady"), S("b", 2, 4, rhythm_pattern="staccato"))[0]
    assert same == 0.0 and diff == 0.5
