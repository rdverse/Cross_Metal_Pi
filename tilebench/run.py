"""Step 1: does tile size or layout change how soon a frame is processed?

python -m tilebench.run            about three minutes on a Mac
python -m tilebench.run --quick    checks that everything works, with a small model
"""

import argparse
import json
import os
import platform
import random
import subprocess
import sys
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from statistics import median

import mlx.core as mx
import numpy as np

from .frames import FRAME_BYTES, LAYOUTS, PIECES, make_frame
from .receiver import FULL_WIDTH, SMALL_WIDTH, WORK, Model, Receiver
from .verdict import NEEDED, judge_all

LINKS = {"gigabit": 117e6, "slow": 25e6}  # bytes per second
SETTINGS = [(pieces, layout) for pieces in PIECES for layout in LAYOUTS]
LINK_TOLERANCE = 0.05


@contextmanager
def helper(module, *arguments):
    """Run one of the other processes and yield the port it listens on."""
    command = [sys.executable, "-m", f"tilebench.{module}", *map(str, arguments)]
    process = subprocess.Popen(command, stdout=subprocess.PIPE, text=True)
    try:
        port = process.stdout.readline()
        if not port:
            raise RuntimeError(f"{module} did not start")
        yield int(port)
    finally:
        process.terminate()
        process.wait()


def close_enough(answer, reference):
    return answer.shape == reference.shape and np.allclose(answer, reference, rtol=0, atol=1e-2)


def check_answers(receivers, models):
    """Every setting must give the reference answer. Otherwise the timings mean nothing."""
    frame = make_frame(1)
    for work, model in models.items():
        reference = model.answer(frame)
        for link, receiver in receivers.items():
            for pieces, layout in SETTINGS:
                answer, _ = receiver.run(model, 1, pieces, layout)
                if not close_enough(answer, reference):
                    sys.exit(f"Wrong answer: {pieces} pieces, {layout}, {work}, {link}. Nothing was timed.")


def measure(receivers, models, rounds, frames):
    """Time every combination once per round, in a new random order each round."""
    order = [(link, work, setting) for link in receivers for work in models for setting in SETTINGS]
    shuffle = random.Random(0).shuffle
    results = []
    for number in range(rounds):
        shuffle(order)
        for link, work, (pieces, layout) in order:
            samples = [
                receivers[link].run(models[work], frame, pieces, layout)[1] for frame in range(frames + 1)
            ][1:]  # the first frame warms up this setting
            results.append(
                {"round": number, "link": link, "work": work, "pieces": pieces, "layout": layout}
                | {name: median(sample[name] for sample in samples) for name in samples[0]}
            )
        print(f"  round {number + 1} of {rounds}", flush=True)
    return results


def link_errors(results):
    """How far each link was from its set speed, from whole frames sent as rows."""
    errors = {}
    for link, speed in LINKS.items():
        times = [
            r["arrival_ms"]
            for r in results
            if r["link"] == link and r["pieces"] == 1 and r["layout"] == "rows"
        ]
        errors[link] = median(times) / (FRAME_BYTES / speed * 1e3) - 1
    return errors


def verdicts(results):
    found = []
    for link in LINKS:
        for work in WORK:
            rounds = {}
            for r in results:
                if (r["link"], r["work"]) == (link, work):
                    rounds.setdefault(r["round"], {})[r["pieces"], r["layout"]] = r["latency_ms"]
            found.append(
                {"link": link, "work": work, "answers": judge_all([rounds[n] for n in sorted(rounds)])}
            )
    return found


def machine():
    chip = platform.processor() or platform.machine()
    if sys.platform == "darwin":
        chip = subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True, check=True
        ).stdout.strip()
    return {
        "chip": chip,
        "system": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "mlx": mx.__version__,
        "numpy": np.__version__,
        "gpu": mx.default_device().type == mx.DeviceType.gpu,
        "load_at_start": round(os.getloadavg()[0], 2),
    }


def show(results, found, errors):
    for one in found:
        link, work = one["link"], one["work"]
        print(f"\n{link} link, {work} work per piece: middle latency in ms (lowest to highest round)")
        for pieces in PIECES:
            cells = []
            for layout in LAYOUTS:
                times = [
                    r["latency_ms"]
                    for r in results
                    if (r["link"], r["work"], r["pieces"], r["layout"]) == (link, work, pieces, layout)
                ]
                cells.append(f"{layout} {median(times):6.1f} ({min(times):.1f} to {max(times):.1f})")
            print(f"  {pieces:2} pieces   " + "   ".join(cells))
        for question, a in one["answers"].items():
            print(
                f"  {question:9} {'matters' if a['matters'] else 'does not matter':15} "
                f"{a['gain']:+.1%} ({a['lowest_gain']:+.1%} to {a['highest_gain']:+.1%}) "
                f"with {a['best'][0]} pieces, {a['best'][1]}, against {a['baseline'][0]}, {a['baseline'][1]}"
            )
    print()
    for link, error in errors.items():
        print(f"The {link} link ran {error:+.1%} from its set time.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--quick", action="store_true", help="two short rounds with a small model")
    quick = parser.parse_args().quick
    rounds, frames, width = (2, 1, SMALL_WIDTH) if quick else (8, 5, FULL_WIDTH)

    about = machine()
    models = {work: Model(layers, width) for work, layers in WORK.items()}
    with (
        helper("sender") as sender,
        helper("link", sender, LINKS["gigabit"]) as gigabit,
        helper("link", sender, LINKS["slow"]) as slow,
    ):
        receivers = {"gigabit": Receiver(gigabit), "slow": Receiver(slow)}
        print("Checking that every setting gives the same answer")
        check_answers(receivers, models)
        print("Measuring")
        results = measure(receivers, models, rounds, frames)

    found, errors = verdicts(results), link_errors(results)
    show(results, found, errors)

    warnings = []
    if not about["gpu"]:
        warnings.append("This did not run on a Mac GPU, so the timings say nothing about the plan.")
    if quick:
        warnings.append("This was a quick run with a small model, so do not judge the plan by it.")
    for link, error in errors.items():
        if abs(error) > LINK_TOLERANCE:
            warnings.append(
                f"The {link} link was more than {LINK_TOLERANCE:.0%} off its set speed. Do not use it."
            )
    for warning in warnings:
        print("WARNING:", warning)

    folder = Path("results")
    folder.mkdir(exist_ok=True)
    now = datetime.now(UTC)
    path = folder / f"{now:%Y%m%d-%H%M%S}.json"
    record = {
        "time": now.isoformat(timespec="seconds"),
        "machine": about,
        "warnings": warnings,
        "needed_gain": NEEDED,
        "link_errors": errors,
        "verdicts": found,
        "results": results,
    }
    path.write_text(json.dumps(record, indent=1) + "\n")
    print(f"\nSaved to {path}")


if __name__ == "__main__":
    main()
