"""Step 1: does tile size or layout change how soon a frame is processed?

python -m tilebench.run            about three minutes on a Mac
python -m tilebench.run --quick    checks that everything works, with a small model
python -m tilebench.run --camera pi.local:7200
                                   uses a camera on another machine, over the real network
"""

import argparse
import json
import os
import platform
import random
import re
import select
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
BUSY_LOAD = 3  # programs already running at the start; the test itself needs about three cores
START_LIMIT, STOP_LIMIT = 30, 2  # seconds for another process to get ready, and to end when asked
SLOW_ROUND, NOISY = 1.25, 0.10  # see noisy_share


@contextmanager
def helper(module, *arguments):
    """Run one of the other processes and yield the port it listens on."""
    command = [sys.executable, "-m", f"tilebench.{module}", *map(str, arguments)]
    process = subprocess.Popen(command, stdout=subprocess.PIPE, text=True)
    try:
        if not select.select([process.stdout], [], [], START_LIMIT)[0]:
            raise TimeoutError(f"{module} was not ready after {START_LIMIT} seconds")
        port = process.stdout.readline()
        if not port:
            raise ChildProcessError(f"{module} did not start")
        yield int(port)
    finally:
        process.terminate()
        try:
            process.wait(STOP_LIMIT)
        except subprocess.TimeoutExpired:
            process.kill()  # on Linux, a paused process ignores the polite request
            process.wait()


@contextmanager
def connect(camera=None):
    """Yield {link: receiver}: slowed links on this machine, or the real network to a camera elsewhere."""
    if camera:
        yield {"network": Receiver("network", camera)}
        return
    with (
        helper("sender") as sender,
        helper("link", sender, LINKS["gigabit"]) as gigabit,
        helper("link", sender, LINKS["slow"]) as slow,
    ):
        ports = {"gigabit": gigabit, "slow": slow}
        yield {link: Receiver(link, ("127.0.0.1", port)) for link, port in ports.items()}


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


def links_in(results):
    return sorted({r["link"] for r in results})


def link_speeds(results):
    """Bytes per second on each link, from whole frames sent as rows."""
    speeds = {}
    for link in links_in(results):
        times = [
            r["arrival_ms"]
            for r in results
            if r["link"] == link and r["pieces"] == 1 and r["layout"] == "rows"
        ]
        speeds[link] = FRAME_BYTES / median(times) * 1e3
    return speeds


def link_errors(speeds):
    """How much longer than set each slowed link took. A real network has no set speed, so it is left out."""
    return {link: LINKS[link] / speed - 1 for link, speed in speeds.items() if link in LINKS}


def verdicts(results):
    found = []
    for link in links_in(results):
        for work in WORK:
            rounds = {}
            for r in results:
                if (r["link"], r["work"]) == (link, work):
                    rounds.setdefault(r["round"], {})[r["pieces"], r["layout"]] = r["latency_ms"]
            found.append(
                {"link": link, "work": work, "answers": judge_all([rounds[n] for n in sorted(rounds)])}
            )
    return found


def noisy_share(results):
    """The share of settings with a round at least 25% slower than usual: other work got in the way."""
    times = {}
    for r in results:
        times.setdefault((r["link"], r["work"], r["pieces"], r["layout"]), []).append(r["latency_ms"])
    return sum(max(t) >= SLOW_ROUND * median(t) for t in times.values()) / len(times)


def read_power(source, settings):
    """Read what macOS prints for `pmset -g batt` and `pmset -g`."""
    power = {"on_battery": "Battery Power" in source}
    if saving := re.search(r"lowpowermode\s+(\d)", settings):
        power["low_power_mode"] = saving[1] == "1"
    return power


def machine():
    def ask(*command):
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()

    about = {
        "chip": platform.processor() or platform.machine(),
        "system": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "mlx": mx.__version__,
        "numpy": np.__version__,
        "gpu": mx.default_device().type == mx.DeviceType.gpu,
        "load_at_start": round(os.getloadavg()[0], 2),
    }
    if sys.platform == "darwin":
        about["chip"] = ask("sysctl", "-n", "machdep.cpu.brand_string")
        about |= read_power(ask("pmset", "-g", "batt"), ask("pmset", "-g"))
    return about


def reasons_for_doubt(about, quick, errors, noisy):
    """Every reason not to act on this run."""
    reasons = []
    if not about["gpu"]:
        reasons.append("This did not run on a Mac GPU, so the timings say nothing about the plan.")
    if quick:
        reasons.append("This was a quick run with a small model, so do not judge the plan by it.")
    if about.get("on_battery"):
        reasons.append("The Mac was on battery. Plug it in and run this again.")
    if about.get("low_power_mode"):
        reasons.append(
            "The Mac was in Low Power Mode, which slows it down. Turn that off and run this again."
        )
    if about["load_at_start"] > BUSY_LOAD:
        reasons.append("The machine was busy at the start. Close other apps and run this again.")
    if noisy > NOISY:
        reasons.append(
            f"{noisy:.0%} of the settings had a very slow round. Close other apps and run this again."
        )
    for link, error in errors.items():
        if abs(error) > LINK_TOLERANCE:
            reasons.append(
                f"The {link} link was more than {LINK_TOLERANCE:.0%} off its set speed. Do not use it."
            )
    return reasons


def save(name, about, record):
    folder = Path("results")
    folder.mkdir(exist_ok=True)
    now = datetime.now(UTC)
    path = folder / f"{name}-{now:%Y%m%d-%H%M%S}.json"
    record = {"time": now.isoformat(timespec="seconds"), "machine": about} | record
    path.write_text(json.dumps(record, indent=1) + "\n")
    return path


def show(results, found, speeds, errors):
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
    for link, speed in speeds.items():
        compared = f", {errors[link]:+.1%} from its set time" if link in errors else ""
        print(f"The {link} link carried {speed / 1e6:.1f} MB/s{compared}.")


def address(text):
    """Read HOST:PORT."""
    host, _, port = text.rpartition(":")
    if not host:
        raise ValueError
    return host.strip("[]"), int(port)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--quick", action="store_true", help="two short rounds with a small model")
    parser.add_argument(
        "--camera", type=address, metavar="HOST:PORT", help="where tilebench.sender --port runs"
    )
    options = parser.parse_args()
    quick, camera = options.quick, options.camera
    rounds, frames, width = (2, 1, SMALL_WIDTH) if quick else (8, 5, FULL_WIDTH)

    about = machine()
    models = {work: Model(layers, width) for work, layers in WORK.items()}
    try:
        with connect(camera) as receivers:
            print("Checking that every setting gives the same answer", flush=True)
            check_answers(receivers, models)
            print("Measuring", flush=True)
            results = measure(receivers, models, rounds, frames)
    except OSError as error:  # includes every lost connection and passed time limit
        sys.exit(f"Stopped, and nothing was saved. {error}")

    speeds, found, noisy = link_speeds(results), verdicts(results), noisy_share(results)
    errors = link_errors(speeds)
    show(results, found, speeds, errors)
    warnings = reasons_for_doubt(about, quick, errors, noisy)
    for warning in warnings:
        print("WARNING:", warning)

    record = {
        "warnings": warnings,
        "needed_gain": NEEDED,
        "two_machines": camera is not None,
        "link_speeds": speeds,
        "link_errors": errors,
        "noisy_share": noisy,
        "verdicts": found,
        "results": results,
    }
    print(f"\nSaved to {save('tiles', about, record)}")


if __name__ == "__main__":
    main()
