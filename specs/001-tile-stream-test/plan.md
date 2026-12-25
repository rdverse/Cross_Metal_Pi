# Implementation Plan: Does tile size or layout matter?

**Branch**: `001-tile-stream-test` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

## Summary

Three processes on one Mac pass frames through a slowed connection. The GPU process asks for a frame, starts on each piece as it arrives, and stops the clock when the answer is ready.

```text
 camera process            link process              GPU process
 numpy only        ---->   117 or 25 MB/s   ---->    MLX
 cut, maybe pack           passes bytes on           work on each piece as it lands,
                           at a set speed            then on the whole frame
      ^                                                  |
      +---------------- "send frame 3, 17 pieces" -------+
```

## Technical Context

**Language/Version**: Python 3.12 or newer
**Primary Dependencies**: numpy 2.5.5 everywhere, MLX 0.33.0 on the Mac only, pytest for the tests
**Storage**: one JSON file per run in `results/`, ignored by git
**Target Platform**: macOS 15 or newer on Apple silicon. It also runs on Linux to check answers, never to judge speed
**Project Type**: command-line test
**Constraints**: no administrator rights, no network beyond the machine itself

## Constitution Check

| Principle | How this plan meets it |
|---|---|
| Check before you commit | Tests plus `--quick`, which runs every setting end to end with a small model |
| Decide what would stop you first | SC-001 to SC-004, written before any run on the Mac |
| Right answer first | Every setting is compared with the reference before timing |
| Fair measurements | Shuffled order, warm-up dropped, separate rounds for picking and judging |
| Say what is not known | Warnings for a wrong or busy machine, a quick run, uneven rounds and an inaccurate link |
| Few parts | Seven small files, one extra dependency on the Mac |

## Project Structure

```text
tilebench/
  frames.py     the frame, the cuts, the packing and the messages
  sender.py     camera process
  link.py       slowed cable
  receiver.py   GPU process and its small model
  verdict.py    the rules in SC-001
  run.py        starts everything, measures, prints and saves
  idle.py       a separate check: does the Mac get slower while it waits?
tests/          one file per part
```

## Choices

- **The GPU process keeps the only clock.** Two machines' clocks never have to agree, so the same code can time a real Pi later.
- **The link is its own process.** It spins to hit the exact moment for each chunk, which would slow the camera process if they shared one.
- **One answer per place in the frame.** An averaged answer would hide pieces that arrive in the wrong order.
- **Two amounts of early work.** Streaming can only save work that overlaps the transfer, so the light case is expected to fail. See [research.md](research.md).
