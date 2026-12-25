import pytest

from tilebench.verdict import judge, judge_all

WHOLE, TILES = (1, "rows"), (17, "rows")
WHOLE_PACKED, TILES_PACKED = (1, "patches"), (17, "patches")


def test_a_steady_gain_of_ten_percent_matters():
    result = judge([{WHOLE: 100, TILES: 90}] * 4, [WHOLE, TILES], WHOLE)
    assert result["matters"]
    assert result["best"] == TILES
    assert result["gain"] == pytest.approx(0.10)


def test_a_smaller_gain_does_not_matter():
    assert not judge([{WHOLE: 100, TILES: 91}] * 4, [WHOLE, TILES], WHOLE)["matters"]


def test_one_worse_round_is_enough_to_say_no():
    good, bad = {WHOLE: 100, TILES: 70}, {WHOLE: 100, TILES: 101}
    assert not judge([good, good, good, bad, good, good], [WHOLE, TILES], WHOLE)["matters"]


def test_a_lucky_round_used_for_picking_is_not_used_for_judging():
    lucky, usual = {WHOLE: 100, TILES: 50}, {WHOLE: 100, TILES: 100}
    result = judge([lucky, usual], [WHOLE, TILES], WHOLE)
    assert result["best"] == TILES
    assert result["gain"] == 0
    assert not result["matters"]


def test_nothing_beats_the_baseline():
    result = judge([{WHOLE: 100, TILES: 120}] * 2, [WHOLE, TILES], WHOLE)
    assert result["best"] == WHOLE
    assert not result["matters"]


def test_one_round_cannot_be_judged():
    with pytest.raises(ValueError):
        judge([{WHOLE: 100, TILES: 50}], [WHOLE, TILES], WHOLE)


def test_layout_gets_no_credit_for_what_tile_size_does():
    answers = judge_all([{WHOLE: 100, TILES: 80, WHOLE_PACKED: 98, TILES_PACKED: 79}] * 4)
    assert answers["tile size"]["matters"]
    assert answers["both"]["matters"]
    assert answers["layout"]["baseline"] == TILES
    assert not answers["layout"]["matters"]
