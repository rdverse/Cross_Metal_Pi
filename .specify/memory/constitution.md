# Cross_Metal_Pi Constitution

## Core Principles

### I. Check before you commit
Nothing is committed until its checks have passed on the exact files being committed: the tests, and one quick run of anything that can be run. If a check could not be run, the commit or pull request says so.

### II. Decide what would stop you first
Every step of the plan states, before any measuring, which result means continue and which means stop or change direction. The rule is not changed after the numbers are in. Cheap checks come before expensive ones, and before buying anything.

### III. Right answer first, speed second
Every version of a pipeline must give the same answer as a simple reference before it is timed. A fast wrong answer is a failure.

### IV. Fair measurements
- Compare against the simplest thing that could win, not against a weak version.
- Pick the best setting on one set of rounds and judge it on another.
- Mix the order of settings, drop the warm-up, and show the middle value with its range.
- Save the machine, versions and settings with every result. Leave out a reading that is missing. Never write zero for it.

### V. Say what is not known
Label each claim as measured, calculated, read somewhere, or guessed. A result from one machine is not stated as true for another. Timings from a machine without an Apple GPU are never used as evidence about the Mac.

### VI. Few parts
Add a file, setting or dependency only when the current step needs it. The part that runs on the Raspberry Pi stays small enough to install on a bare system.

## This is a public repository

No names, email addresses, computer names, network addresses or results from private repositories go into files, commits or pull requests. Measured results stay in `results/`, which git ignores, until the owner chooses to publish them.

## How work happens

1. Each step of the plan gets a folder in `specs/`, made with Spec Kit: what and why in `spec.md`, how in `plan.md`, evidence in `research.md`, and the work in `tasks.md`.
2. The spec is settled before the code. Keep each document as short as the step allows.
3. Each change is one small pull request, and the owner merges it.

## Governance

This file wins over other documents here. Changing it takes a pull request that says why, and raises the version: the first number when a principle is removed or reversed, the second when one is added, the third for wording.

**Version**: 1.0.0 | **Ratified**: 2026-12-25 | **Last Amended**: 2026-12-25
