# Feature Specification: Does tile size or layout matter?

**Feature Branch**: `001-tile-stream-test`

**Created**: 2026-12-25

**Status**: Built and tried on a Mac, waiting for a run without warnings

**Input**: Step 1 of the research plan: "Test on the Mac alone, before buying anything. Send tiles between two processes over a slowed-down local link, and compare layouts and tile sizes on the GPU."

## Why

The research idea is a compiler that chooses where to split a vision pipeline between a Raspberry Pi and a Mac, how big the streamed tiles are, and how their pixels are laid out. That is only worth building if these choices change the result. This test finds out for tile size and layout, using only the Mac.

## User Scenarios & Testing

### User Story 1 - Get a yes or no before spending money (Priority: P1)

The owner runs one command on the Mac and learns whether tile size and layout matter, separately, for each link speed and amount of work.

**Why this priority**: It decides whether the project continues as planned.

**Independent Test**: Run the command and read the verdicts it prints.

**Acceptance Scenarios**:

1. **Given** a Mac with an Apple chip, **When** the full test runs, **Then** it prints a verdict for tile size, layout and both together, for each link speed and amount of work.
2. **Given** a setting that gives a different answer from the reference, **When** the test starts, **Then** it stops and names the setting, and nothing is timed.

### User Story 2 - Trust the result (Priority: P1)

The owner can see whether a run is good enough to act on.

**Why this priority**: A wrong yes would lead to buying hardware and months of work.

**Independent Test**: Run on a machine without an Apple GPU and see the warning.

**Acceptance Scenarios**:

1. **Given** a machine without an Apple GPU, **When** the test finishes, **Then** it warns that the timings say nothing about the plan.
2. **Given** a link that ran more than 5% off its set speed, **When** the test finishes, **Then** it warns not to use that link's results.
3. **Given** a Mac that is on battery, in Low Power Mode or busy, **When** the test finishes, **Then** it warns not to act on the run.

### User Story 3 - Know what waiting costs (Priority: P2)

The owner learns whether the Mac gets slower while it waits for data, and whether the processor or the GPU causes it.

**Why this priority**: Trial runs suggested it. If it is true, some of what looks like a gain from tiles comes from keeping the Mac awake, and a planner has to count both.

**Independent Test**: Run `python -m tilebench.idle` and read its last lines.

**Acceptance Scenarios**:

1. **Given** the same work after waits of 0 to 80 ms, **When** the check finishes, **Then** it says whether the work got at least 10% slower, and what the main cause is.

### Edge Cases

- The best setting is the simple one: the gain is zero and the verdict is "does not matter".
- One lucky round: it cannot decide the verdict, because picking and judging use different rounds.
- The sender or link stops in the middle of a frame: the run fails with an error and saves nothing.

## Requirements

- **FR-001**: The test MUST run on the Mac alone, with a camera process, a slowed link and a GPU process.
- **FR-002**: Latency MUST be measured on one clock, from asking for a frame to having the finished answer. It MUST include packing on the sender.
- **FR-003**: It MUST cover 1, 2, 4, 17, 34 and 68 pieces, in plain rows and in packed 16x16 patches.
- **FR-004**: It MUST cover two link speeds, 117 MB/s (gigabit Ethernet) and 25 MB/s (a slow link), and two amounts of work that can start before the whole frame has arrived.
- **FR-005**: Every setting MUST give the same answer as a reference made without the link, before anything is timed.
- **FR-006**: Tile size and layout MUST get separate verdicts. Layout is compared with the best tile size in plain rows, so it gets no credit for streaming.
- **FR-007**: The camera process MUST need only Python and numpy, so that it can later run on a Raspberry Pi.
- **FR-008**: Each run MUST save its timings, verdicts, machine and versions, with nothing that identifies a person or computer.
- **FR-009**: It MUST warn when the Mac is on battery, in Low Power Mode or busy at the start, and when more than 10% of the settings have a round at least 25% slower than usual.
- **FR-010**: A separate check MUST time the same work after waits of 0 to 80 ms spent asleep, with the processor busy, and with the GPU busy.

## Success Criteria

Decided on 2026-12-25, before any run on the Mac:

- **SC-001**: A choice **matters** if it lowers middle latency by at least 10% and is better in every judged round.
- **SC-002**: **Continue as planned** if tile size matters in at least one of the four cases.
- **SC-003**: **Drop layout** from the research question if it matters in none of the four cases.
- **SC-004**: **Stop and rethink** if neither matters anywhere.
- **SC-005**: The full test takes under five minutes on the Mac.

Added later on 2026-12-25, after trial runs showed that a busy Mac can change a verdict. The rules above have not changed:

- **SC-006**: Only runs without warnings count for SC-002 to SC-004.

## Assumptions

- The frame is 1920x1088 grayscale, one byte a pixel. 1088 is 1080 rounded up to whole patches.
- The model has random weights. This tests time, not accuracy.
- The link models speed only. It leaves out the small fixed delay, lost packets and changing speed of a real network.
- The Mac packs patches faster than a Pi would, so packed layouts look slightly better here than they will on real hardware.
- Compressed video, a real Pi and splitting the model are left to step 2.
