import os
import signal
import subprocess
import sys
import time

import numpy as np
import pytest

from tilebench import run
from tilebench.frames import FRAME_BYTES, make_frame
from tilebench.receiver import SMALL_WIDTH, WORK, Model
from tilebench.run import (
    LINKS,
    SETTINGS,
    address,
    check_answers,
    close_enough,
    connect,
    helper,
    link_errors,
    link_speeds,
    noisy_share,
    read_power,
    reasons_for_doubt,
    verdicts,
)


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
    errors = link_errors(link_speeds(results_where(lambda *_: 100)))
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


GOOD = {"gpu": True, "load_at_start": 1.5, "on_battery": False, "low_power_mode": False}


def test_a_clean_run_has_no_warnings():
    assert reasons_for_doubt(GOOD, quick=False, errors={"slow": 0.01}, noisy=0.02) == []


@pytest.mark.parametrize(
    ("problem", "words"),
    [
        ({"gpu": False}, "not run on a Mac GPU"),
        ({"on_battery": True}, "on battery"),
        ({"low_power_mode": True}, "Low Power Mode"),
        ({"load_at_start": 9.5}, "busy at the start"),
    ],
)
def test_a_bad_machine_state_gets_one_warning(problem, words):
    (warning,) = reasons_for_doubt(GOOD | problem, quick=False, errors={}, noisy=0)
    assert words in warning


def test_a_bad_run_gets_a_warning():
    assert "quick run" in reasons_for_doubt(GOOD, quick=True, errors={}, noisy=0)[0]
    assert "50% of the settings" in reasons_for_doubt(GOOD, quick=False, errors={}, noisy=0.5)[0]
    assert "slow link" in reasons_for_doubt(GOOD, quick=False, errors={"slow": -0.06}, noisy=0)[0]


def test_noisy_settings_are_counted():
    results = results_where(lambda *_: 100)
    assert noisy_share(results) == 0
    for r in results:
        if r["round"] == 2 and (r["link"], r["work"]) == ("slow", "light"):
            r["latency_ms"] = 130
    assert noisy_share(results) == 0.25


def test_the_power_state_is_read_from_what_macos_prints():
    battery = "Now drawing from 'Battery Power'\n -InternalBattery-0 (id=1)\t80%; discharging; 5:10 remaining"
    plugged = "Now drawing from 'AC Power'\n -InternalBattery-0 (id=1)\t80%; charging; 1:10 remaining"
    assert read_power(battery, " lowpowermode         1\n") == {"on_battery": True, "low_power_mode": True}
    assert read_power(plugged, " lowpowermode         0\n") == {"on_battery": False, "low_power_mode": False}
    assert read_power(plugged, " sleep                1\n") == {"on_battery": False}


def test_a_real_network_gets_verdicts_and_a_speed_but_no_error():
    results = [r | {"link": "network"} for r in results_where(lambda *_: 100) if r["link"] == "slow"]
    assert [(one["link"], one["work"]) for one in verdicts(results)] == [("network", work) for work in WORK]
    speeds = link_speeds(results)
    assert speeds == {"network": pytest.approx(LINKS["slow"] / 1.02)}
    assert link_errors(speeds) == {}


def test_a_camera_address_is_a_host_and_a_port():
    assert address("pi.local:7200") == ("pi.local", 7200)
    assert address("[fe80::1]:7200") == ("fe80::1", 7200)
    for wrong in ("pi.local", ":7200", "pi.local:"):
        with pytest.raises(ValueError):
            address(wrong)


def test_a_camera_started_by_hand_gives_the_right_answer():
    """The two-machine path, with both ends on this machine."""
    with helper("sender", "--port", 0) as port, connect(("127.0.0.1", port)) as receivers:
        model = Model(WORK["light"], SMALL_WIDTH)
        for pieces, layout in ((1, "rows"), (17, "patches")):
            answer, _ = receivers["network"].run(model, 1, pieces, layout)
            assert close_enough(answer, model.answer(make_frame(1)))


def fake_module(monkeypatch, code):
    """Make helper start this code instead of a module, and return the processes it starts."""
    started, real = [], subprocess.Popen

    def start(command, **options):
        started.append(real([sys.executable, "-c", code], **options))
        return started[-1]

    monkeypatch.setattr(run.subprocess, "Popen", start)
    return started


def test_a_process_that_never_gets_ready_is_an_error(monkeypatch):
    monkeypatch.setattr(run, "START_LIMIT", 0.3)
    started = fake_module(monkeypatch, "import time; time.sleep(60)")
    with pytest.raises(TimeoutError, match="sender was not ready after 0.3 seconds"), helper("sender"):
        pass
    assert started[0].poll() is not None


def test_a_process_that_dies_at_the_start_is_an_error(monkeypatch):
    fake_module(monkeypatch, "")
    with pytest.raises(ChildProcessError, match="sender did not start"), helper("sender"):
        pass


def test_a_paused_process_is_still_ended(monkeypatch):
    monkeypatch.setattr(run, "STOP_LIMIT", 0.3)
    started = fake_module(monkeypatch, "import time; print(1, flush=True); time.sleep(60)")
    begin = time.perf_counter()
    with helper("sender"):
        os.kill(started[0].pid, signal.SIGSTOP)
        os.waitpid(started[0].pid, os.WUNTRACED)  # returns once it is really paused
    # Linux only ends a paused process by force. macOS ends it when asked.
    assert started[0].returncode in (-signal.SIGTERM, -signal.SIGKILL)
    assert time.perf_counter() - begin < 10


def test_a_process_that_refuses_to_end_is_killed(monkeypatch):
    monkeypatch.setattr(run, "STOP_LIMIT", 0.3)
    code = "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); print(1, flush=True); time.sleep(60)"
    started = fake_module(monkeypatch, code)
    with helper("sender"):
        pass
    assert started[0].returncode == -signal.SIGKILL
