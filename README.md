# Cross_Metal_Pi

A research project: can a compiler split one vision pipeline between a Raspberry Pi and a Mac, and choose the split, the tile size and the pixel layout together?

**Status: step 1. The compiler does not exist yet.** What exists is `tilebench`, a speed test that runs on one Mac. It finds out whether tile size and pixel layout change the result at all, before anything is built or bought.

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
| `python -m tilebench.idle` | Checks whether the Mac gets slower while it waits for data |

Every run saves its numbers in `results/`, which git ignores. Do not act on a run that prints a warning.

## Read more

| You want to know | Read |
|---|---|
| How the code works, down to each byte, tensor and function | [Technical documentation](docs/README.md) |
| What step 1 must show, and what would stop the project | [Spec](specs/001-tile-stream-test/spec.md) |
| Why the test is built this way | [Plan](specs/001-tile-stream-test/plan.md) |
| What was calculated or checked beforehand | [Research](specs/001-tile-stream-test/research.md) |
| The rules every change follows | [Principles](.specify/memory/constitution.md) |

## Work on it

Each step of the project gets a folder in `specs/`, made with [Spec Kit](https://github.com/github/spec-kit) 1.5.1. In Claude Code, start a new step with `/speckit-specify`.

Before every commit, run the tests and `.venv/bin/python -m tilebench.run --quick`. The tests also fail when the code and the [technical documentation](docs/README.md#keep-it-true) disagree.
