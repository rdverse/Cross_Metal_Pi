# Implementation Plan: Stop on a stall, and run on two machines

**Branch**: `002-two-machines` | **Date**: 2026-12-31 | **Spec**: [spec.md](spec.md)

## Choices

- **The limit is on silence: 10 seconds without a byte.** The longest normal wait is well under a second, so 10 seconds is never reached by a slow frame.
- **The receiver holds the limit.** Everything passes through it, so one limit covers a stalled camera, link and network. The sender has none, because long pauses between requests are normal there.
- **Processes that do not end are killed.** On Linux, a paused process ignores the request to end, so without this the test would hang while cleaning up.
- **The sender closes the connection on any error**, so a bad request ends at once instead of after 10 seconds.
- **A real network replaces the slowed links.** Putting a slowed link in between would measure the link again, not the network.
- **Two options, one on each side**: `--port` for the sender and `--camera` for the test. No new file, message or dependency.

## Constitution Check

| Principle | How this plan meets it |
|---|---|
| Check before you commit | Tests, `--quick` on one machine, and `--quick` between two separate network stacks |
| Decide what would stop you first | Not a measurement. The spec asks for rules before the first run with a Pi |
| Right answer first | The camera elsewhere goes through the same check of every setting |
| Fair measurements | The clock and its limits are unchanged, and the cost of the time limit was measured |
| Say what is not known | The documentation says it has not run on a Pi |
| Few parts | No new file in `tilebench/`, no new dependency |
