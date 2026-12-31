# Cross_Metal_Pi

A research project: can a compiler split one vision pipeline between a Raspberry Pi and a Mac, and choose the split, the tile size and the pixel layout together?

**Status: step 1. The compiler does not exist yet.** What exists is `tilebench`, a speed test that runs on one Mac, or on a Mac and a Pi. It finds out whether tile size and pixel layout change the result at all, before anything is built or bought.

## How it works

```mermaid
flowchart LR
    camera["Camera process<br/>stands in for the Pi"] -- "pieces of a frame" --> link["Slowed link<br/>117 or 25 MB/s"]
    link -- "same bytes, on time" --> gpu["GPU process<br/>small vision model"]
    gpu -- "send frame 3 in 17 pieces" --> link
    link --> camera
```

The GPU process asks for a frame, starts work on each piece as it lands, and stops the clock when the answer is ready. The test does this for 6 tile sizes, 2 layouts, 2 link speeds and 2 amounts of work.

## Run it

You need a Mac with an Apple chip, macOS 15 or newer, and [uv](https://docs.astral.sh/uv/). Plug the Mac in and close other apps.

```sh
uv venv --python 3.13 .venv
uv pip install -r requirements.txt
.venv/bin/python -m pytest
.venv/bin/python -m tilebench.run
```

| Command | What it does |
|---|---|
| `python -m tilebench.run` | The full test, about three minutes. Prints a verdict |
| `python -m tilebench.run --quick` | Checks that everything works, with a small model |
| `python -m tilebench.run --camera HOST:PORT` | The same test with a [camera on another machine](#with-a-real-pi) |
| `python -m tilebench.idle` | Checks whether the Mac gets slower while it waits for data |

Every run saves its numbers in `results/`, which git ignores. Do not act on a run that prints a warning.

If a process stalls or a connection drops, the test stops within seconds, says where it was, and saves nothing.

### With a real Pi

This has been checked between two separate network stacks on one Linux machine, not yet on a Pi. The Pi needs Python 3.12 or newer, numpy and this repository, at the same commit as on the Mac. On the Pi:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-pi.txt
.venv/bin/python -m tilebench.sender --port 7200
```

It prints `7200` when it is ready, and runs until you press Ctrl-C. Then on the Mac, with your Pi's name or address:

```sh
.venv/bin/python -m tilebench.run --camera pi.local:7200
```

Anyone on the same network can connect to that port. They can only ask for the built-in random test frames, but use it on a network you trust.

## Read more

| You want to know | Read |
|---|---|
| How the code works, down to each byte, tensor and function | [Technical documentation](docs/README.md) |
| What step 1 must show, and what would stop the project | [Spec](specs/001-tile-stream-test/spec.md) |
| Why the test is built this way | [Plan](specs/001-tile-stream-test/plan.md) |
| What changed so that a real Pi can connect | [Spec 002](specs/002-two-machines/spec.md) |
| What was calculated or checked beforehand | [Research](specs/001-tile-stream-test/research.md) |
| The rules every change follows | [Principles](.specify/memory/constitution.md) |

## Work on it

Each step of the project gets a folder in `specs/`, made with [Spec Kit](https://github.com/github/spec-kit) 1.5.1. In Claude Code, start a new step with `/speckit-specify`.

Before every commit, run the tests and `.venv/bin/python -m tilebench.run --quick`. The tests also fail when the code and the [technical documentation](docs/README.md#keep-it-true) disagree.
