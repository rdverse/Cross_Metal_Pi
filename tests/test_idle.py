from tilebench.idle import WAITS, WAYS, explain


def times(asleep, processor, gpu):
    """Work that takes 20 ms at full speed, and this much longer after the longest wait."""
    lost = dict(zip(WAYS, (asleep, processor, gpu), strict=True))
    return {(way, wait): 20 + lost[way] * wait / WAITS[-1] for way in WAYS for wait in WAITS}


def test_a_small_loss_is_not_called_slower():
    assert "does not get slower" in explain(times(1.9, 0, 0))


def test_the_gpu_is_blamed_when_only_gpu_work_helps():
    assert "GPU is the main cause" in explain(times(9, 8, 1))


def test_the_processor_is_blamed_when_keeping_it_busy_helps():
    assert "processor is the main cause" in explain(times(9, 2, 1))


def test_an_unclear_cause_is_called_unclear():
    assert "unclear" in explain(times(9, 8, 7))
