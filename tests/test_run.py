import numpy as np
import pytest

from tilebench.frames import FRAME_BYTES
from tilebench.receiver import WORK
from tilebench.run import LINKS, SETTINGS, check_answers, link_errors, verdicts


def results_where(latency):
    return [
        {
            "round": number,
            "link": link,
            "work": work,
            "pieces": pieces,
            "layout": layout,
            "latency_ms": latency(link, work, pieces, layout),
            "arrival_ms": FRAME_BYTES / speed * 1e3 * 1.02,
        }
        for number in range(4)
        for link, speed in LINKS.items()
        for work in WORK
        for pieces, layout in SETTINGS
    ]


def test_each_link_and_work_gets_its_own_verdict():
    def latency(link, work, pieces, layout):
        return 80 if (link, work, pieces, layout) == ("gigabit", "heavy", 17, "rows") else 100

    found = {(one["link"], one["work"]): one["answers"] for one in verdicts(results_where(latency))}
    assert len(found) == len(LINKS) * len(WORK)
    for case, answers in found.items():
        assert answers["tile size"]["matters"] == (case == ("gigabit", "heavy"))
        assert not answers["layout"]["matters"]


def test_link_errors_are_measured_against_the_set_speed():
    errors = link_errors(results_where(lambda *_: 100))
    assert all(abs(error - 0.02) < 1e-9 for error in errors.values())


class FakeModel:
    def answer(self, frame):
        return np.zeros(4)


class FakeReceiver:
    """Gives the right answer, except for one setting."""

    def __init__(self, wrong=None):
        self.wrong = wrong

    def run(self, model, number, pieces, layout):
        return np.full(4, float((pieces, layout) == self.wrong)), {}


def test_a_wrong_answer_stops_the_run_and_names_the_setting():
    check_answers({"gigabit": FakeReceiver()}, {"light": FakeModel()})
    with pytest.raises(SystemExit, match="17 pieces, patches, light, gigabit"):
        check_answers({"gigabit": FakeReceiver((17, "patches"))}, {"light": FakeModel()})
