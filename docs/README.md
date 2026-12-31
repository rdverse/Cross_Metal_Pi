# Technical documentation

How `tilebench` works, from the whole system down to single bytes and functions. It describes the code as it is. The reasons and the pass or fail rules are in the [spec](../specs/001-tile-stream-test/spec.md) and [plan](../specs/001-tile-stream-test/plan.md).

## Read it from the top down

| Level | Page | Answers |
|---|---|---|
| 1. System | [Architecture](architecture.md) | Which processes run, how they start and stop, what is missing |
| 2. Bytes | [Protocol and pixel layouts](protocol.md) | What crosses each socket, and where each pixel sits |
| 3. Tensors | [The model](model.md) | Every shape, weight and operation on the GPU |
| 4. Time | [Timing](timing.md) | What the clock covers, and how the slowed link keeps its speed |
| 5. Numbers | [Results and verdicts](results.md) | How timings become yes or no, and every field in the saved file |
| 6. Functions | Reference, below | Every constant, class and function |

Reference, one page per file: [frames](reference/frames.md), [sender](reference/sender.md), [link](reference/link.md), [receiver](reference/receiver.md), [verdict](reference/verdict.md), [run](reference/run.md), [idle](reference/idle.md).

## Words used here

| Word | Meaning |
|---|---|
| Frame | One 1920x1088 grayscale image, one byte a pixel |
| Patch | A 16x16 square of pixels. A frame has 8160 |
| Piece, band, tile | One full-width horizontal strip of a frame, sent and processed as a unit |
| Layout | The order of a piece's pixels: `rows` or `patches` |
| Link | What frames travel over: `gigabit` or `slow`, both slowed on one machine, or `network`, a real one |
| Setting | One number of pieces with one layout, such as `(17, "rows")` |
| Work | How many layers run on each piece before the frame is complete: `light` or `heavy` |
| Round | One pass over every link, work and setting |

## Keep it true

`tests/test_docs.py` runs with the other tests and fails when:

- a constant, class or function has no entry in its reference page, or an entry no longer exists in the code
- a documented signature or constant value differs from the code
- an example with `>>>` prints something else
- a link between Markdown files points to a missing file or heading

It cannot tell whether a sentence is still true. When you change what a function does, read its entry again.

To document new code:

1. Give each new file in `tilebench/` a page in `reference/` with the same name.
2. List its constants in a table that starts `| Constant | Value |`, with the value written as in the code.
3. Give each class and function a heading that is its signature, without `self`, such as ``### `Model.per_piece(piece, layout)` ``.
4. Say what goes in, what comes out, what happens step by step, how it fails, and why it is done that way where the code does not show it.
5. If a byte, shape or number matters, show it with a `>>>` example, so that the tests check it.
