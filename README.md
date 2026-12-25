# Cross_Metal_Pi

[![CI](https://github.com/rdverse/Cross_Metal_Pi/actions/workflows/ci.yml/badge.svg)](https://github.com/rdverse/Cross_Metal_Pi/actions/workflows/ci.yml)

A research project: can a compiler split one vision pipeline between a Raspberry Pi and a Mac, and choose the split, the tile size and the pixel layout together?

**Now at step 1:** find out on the Mac alone whether tile size and layout matter at all. See the [spec](specs/001-tile-stream-test/spec.md) and [what we know so far](specs/001-tile-stream-test/research.md).

## Run the test

You need a Mac with an Apple chip, macOS 15 or newer, and [uv](https://docs.astral.sh/uv/). Plug the Mac in and close other apps.

```sh
uv venv --python 3.13 .venv
uv pip install -r requirements.txt
.venv/bin/python -m pytest
.venv/bin/python -m tilebench.run
```

The last command prints a verdict and saves the numbers in `results/`, which git ignores.

## Work on it

The project uses [Spec Kit](https://github.com/github/spec-kit) 1.5.1. The [principles](.specify/memory/constitution.md) come first, then one folder per step in `specs/`. In Claude Code, start a new step with `/speckit-specify`.

Before every commit, run the tests and `.venv/bin/python -m tilebench.run --quick`.
