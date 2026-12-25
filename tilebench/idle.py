"""Does the Mac get slower while it waits for data?

    python -m tilebench.idle            about a minute on a Mac
    python -m tilebench.idle --quick    checks that it works, with a small model

Apple chips lower their speed when there is little to do. If the GPU does that
between pieces, a planner has to count it. This times the same work after waits
of different lengths, spent in three ways, to see which part slows down.

How to read it was decided before the first run. See explain().
"""

import argparse
import random
import time
from statistics import median, quantiles

import mlx.core as mx

from .frames import make_frame
from .receiver import FULL_WIDTH, SMALL_WIDTH, WORK, Model
from .run import machine, reasons_for_doubt, save

WAITS = (0, 5, 10, 20, 40, 80)  # ms; a whole frame takes 18 ms on the fast link and 84 ms on the slow one
SLOWER = 0.10


def keep_processor_busy(seconds):
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        pass


def keep_gpu_busy(seconds):
    small = mx.ones((512, 512))
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        mx.eval(small @ small)


WAYS = {"asleep": time.sleep, "processor busy": keep_processor_busy, "GPU busy": keep_gpu_busy}


def measure(work, repeats):
    """Time the work after every kind of wait, in a new random order each time."""
    times = {(way, wait): [] for way in WAYS for wait in WAITS}
    order = list(times)
    shuffle = random.Random(0).shuffle
    for _ in range(repeats):
        shuffle(order)
        for way, wait in order:
            for _ in range(3):
                work()  # every wait starts from full speed
            WAYS[way](wait / 1e3)
            start = time.perf_counter()
            work()
            times[way, wait].append((time.perf_counter() - start) * 1e3)
    return times


def explain(typical):
    """Say what slows down. typical is {(way, wait): middle time in ms}."""
    longest = WAITS[-1]
    lost = {way: typical[way, longest] - typical[way, 0] for way in WAYS}
    if lost["asleep"] < SLOWER * typical["asleep", 0]:
        return "The Mac does not get slower while it waits."
    half = lost["asleep"] / 2
    if lost["processor busy"] <= half:
        cause = "Keeping only the processor busy avoids at least half of that, so the processor is the main cause."
    elif lost["GPU busy"] <= half:
        cause = "Only keeping the GPU busy avoids at least half of that, so the GPU is the main cause."
    else:
        cause = "Neither way of staying busy avoids half of that, so the cause is unclear."
    return f"After {longest} ms of waiting, the same work takes {lost['asleep']:.1f} ms longer. {cause}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--quick", action="store_true", help="two repeats with a small model")
    quick = parser.parse_args().quick
    repeats, width = (2, SMALL_WIDTH) if quick else (30, FULL_WIDTH)

    about = machine()
    model, frame = Model(WORK["heavy"], width), make_frame(1)
    times = measure(lambda: mx.eval(model.whole_frame([model.per_piece(frame, "rows")])), repeats)
    typical = {setting: median(values) for setting, values in times.items()}

    print("Middle time in ms for the same work (middle half of the repeats), after waiting:")
    print(" " * 16 + "".join(f"{wait:>5} ms{'':11}" for wait in WAITS))
    for way in WAYS:
        cells = []
        for wait in WAITS:
            low, _, high = quantiles(times[way, wait], n=4)
            cells.append(f"{typical[way, wait]:6.1f} ({low:4.1f}-{high:4.1f})")
        print(f"{way:16}" + "  ".join(cells))
    print()
    print(explain(typical))

    warnings = reasons_for_doubt(about, quick, errors={}, noisy=0)
    for warning in warnings:
        print("WARNING:", warning)
    record = {
        "warnings": warnings,
        "results": [{"way": way, "wait_ms": wait, "times_ms": t} for (way, wait), t in times.items()],
    }
    print(f"\nSaved to {save('idle', about, record)}")


if __name__ == "__main__":
    main()
