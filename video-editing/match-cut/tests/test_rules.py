import pytest

from scripts import rules


def test_ramp_and_jaccard():
    assert rules.ramp(1, 2, 4) == 0 and rules.ramp(5, 2, 4) == 1 and rules.ramp(3, 2, 4) == 0.5
    assert rules.jac(["a", "b"], ["b", "c"]) == pytest.approx(1 / 3)
    assert rules.jac([], []) == 0


@pytest.mark.parametrize("a,b,expected", [([1, 0], [1, 0], 1.0), ([1, 0], [0.97, 0.25], 1.0),   # 14.5 degrees
                                          ([1, 0], [-1, 0], 0.0), ([1, 0], [0, 1], 1 - 75 / 120),
                                          ([5, 0], [0.1, 0], 1.0)])
def test_direction_is_angle_based_and_length_independent(a, b, expected):
    assert rules.vec(a, b) == pytest.approx(expected, abs=0.01)


def test_zero_or_missing_vector_is_unknown():
    assert rules.vec([0, 0], [1, 0]) is None and rules.vec(None, [1, 0]) is None


def test_perpendicular_motion_is_no_longer_called_half_a_match():
    assert rules.vec([1, 0], [0, 1]) < 0.5


def test_point_is_tight_not_lenient():
    assert rules.point([0.5, 0.5], [0.52, 0.5]) == 1.0
    assert rules.point([0.2, 0.5], [0.8, 0.5]) == 0.0
    assert rules.point([0.5, 0.5], [0.65, 0.5]) == pytest.approx(1 - 0.10 / 0.30)
    assert rules.point(None, [0, 0]) is None


def test_num_tolerance():
    assert rules.num(0.5, 0.5) == 1 and rules.num(0.1, 0.9) == 0 and rules.num(None, 1) is None
    assert rules.num(0.3, 0.4, 0.2) == pytest.approx(0.5)


def test_framing_labels_aliases_and_unknown():
    assert rules.framing("close_up", "close") == 1.0
    assert rules.framing("wide", "medium") == pytest.approx(1 - 2 / 3)
    assert rules.framing("extreme_wide", "close_up") == 0.0
    assert rules.framing("odd", "odd") == 1.0 and rules.framing("odd", "wide") is None and rules.framing(None, "wide") is None


def test_lab_known_values():
    assert rules.lab((255, 255, 255))[0] == pytest.approx(100, abs=0.1)
    assert rules.lab((0, 0, 0))[0] == pytest.approx(0, abs=0.1)
    l, a, b = rules.lab((255, 0, 0))
    assert (l, a, b) == pytest.approx((53.24, 80.09, 67.20), abs=0.3)


def test_colour_similarity_is_symmetric_and_perceptual():
    a, b = ["#D98B35", "#172A44"], ["#D58C38"]
    assert rules.colours(a, b) == pytest.approx(rules.colours(b, a))
    assert rules.colours(["#FFFFFF"], ["#FFFFFF"]) == 1
    assert rules.colours(["#FF0000"], ["#0000FF"]) == 0
    assert rules.colours(["#808080"], ["#858585"]) > 0.9
    assert rules.colours(None, ["#FFFFFF"]) is None and rules.colours([], ["#FFFFFF"]) is None


def test_two_very_different_palettes_that_one_way_nearest_would_hide():
    a = ["#FF0000"]
    b = ["#FF0000", "#00FF00", "#0000FF"]
    assert rules.colours(a, b) < 0.5  # the old one-way check scored this 1.0


@pytest.mark.parametrize("bad", ["red", "#12345", "#GGGGGG", "123456", 5])
def test_invalid_colours_are_rejected(bad):
    with pytest.raises(ValueError, match="#RRGGBB"):
        rules.colours([bad], ["#FFFFFF"])
