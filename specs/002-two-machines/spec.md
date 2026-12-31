# Feature Specification: Stop on a stall, and run on two machines

**Feature Branch**: `002-two-machines`

**Created**: 2026-12-31

**Status**: Built. Checked on Linux, and on a Mac without a second machine. Not yet run on a Raspberry Pi

**Input**: Two limits written down in the [technical documentation](../../docs/architecture.md): the test waits forever if a process stalls, and it only works on one machine.

## Why

Step 2 needs a real Raspberry Pi. Today it could not connect, and one dropped network would leave the test hanging without a word. Fixing both before buying anything means the Pi can be used on the day it arrives.

This changes the tool, not the question. The rules in [spec 001](../001-tile-stream-test/spec.md#success-criteria) are for the test on one Mac and stay as they are. What a run with a real Pi has to show must be written down before the first such run.

## User Scenarios & Testing

### User Story 1 - A stalled test ends (Priority: P1)

**Independent Test**: Pause the camera or link process during a run.

1. **Given** a running test, **When** the camera process, a link or the network goes silent, **Then** the test ends within 15 seconds, says which link it was and how far the frame had come, saves nothing, and leaves no process of its own behind.

### User Story 2 - A camera on another machine (Priority: P1)

**Independent Test**: Start the sender on one machine and the test on another.

1. **Given** a sender started with a port on another machine, **When** the owner runs the test with its address, **Then** every setting is checked against the reference and timed over the real network.
2. **Given** a wrong address, **When** the test starts, **Then** it says that it cannot connect, and where.

## Requirements

- **FR-001**: Every wait for a connection or another process MUST have a time limit.
- **FR-002**: The error MUST name the link, the setting and the number of pieces that had arrived.
- **FR-003**: A sender MUST be reachable from other machines only when asked to be.
- **FR-004**: With a camera on another machine, the test MUST use the real network without a slowed link, and report the speed it measured.
- **FR-005**: Without the new options, the test MUST do and measure the same as before.
- **FR-006**: The camera side MUST still need only Python and numpy.
- **FR-007**: The other machine's address MUST NOT be saved.

## Left out

- What the other machine is. The protocol cannot ask, so note the model of the Pi and how it is connected next to each result.
- Slowing down a real network, compressed video, and splitting the model.
