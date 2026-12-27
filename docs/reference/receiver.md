# `tilebench/receiver.py`

The GPU side: the model, and the client that feeds it. Shapes and costs are in [The model](../model.md).

| Constant | Value | Meaning |
|---|---|---|
| `WORK` | `{'light': 0, 'heavy': 2}` | Per-patch layers that run before the frame is complete |
| `FULL_WIDTH` | `192` | Numbers per patch |
| `SMALL_WIDTH` | `24` | The same for `--quick` and the tests |
| `HEADS` | `6` | Attention heads. Must divide twice the width |
| `FINAL_BLOCKS` | `4` | Transformer blocks on the whole frame |
| `MERGE` | `4` | 4x4 patches become one token |
| `OUTPUTS` | `16` | Numbers per token in the answer |
| `TOKENS` | `PATCH_ROWS // MERGE * (PATCH_COLS // MERGE)` | 17 x 30 = 510 |

### `class Model`

Holds the weights. It keeps no state between frames, so one model serves both links.

### `Model.__init__(layers, width=FULL_WIDTH)`

Makes the weights from seed 0. `layers` is a value from `WORK`. It ends with `mx.eval`, so making the weights is never part of a timing. There are 64 random keys, and the heavy model uses 23.

### `Model.__init__.weights(*shape)`

Returns one random matrix, divided by the square root of its first dimension, which is its input size. Each call uses the next key.

### `Model.__init__.mlp(size)`

Returns the two matrices of an MLP: `size` to `4 * size`, and back.

### `Model.per_piece(piece, layout)`

The work that needs one piece. `piece` is a numpy byte array, in any shape with the right number of pixels. Returns a `(patches, width)` MLX array that has not been computed yet.

`mx.array(piece)` copies the pixels at once, so the caller can reuse its buffer straight away. A wrong `layout` gives no error, only a wrong answer, which `check_answers` catches.

### `Model.whole_frame(pieces)`

The work that needs every piece. `pieces` is the list of `per_piece` results, top to bottom. Returns a `(510, 16)` MLX array that has not been computed yet.

### `Model.answer(frame)`

The reference: runs both halves on a whole frame in `rows`, with no network, and returns a numpy array.

### `_norm(x)`

Layer normalization over the last dimension, without weights. `1e-5` keeps it from dividing by zero.

### `_mlp(x, layer)`

Normalize, multiply, ReLU, multiply. `layer` is a pair from `mlp`. The caller adds the input back.

### `class Receiver`

One connection to one link, with a buffer for one frame that is reused for every request.

### `Receiver.__init__(port)`

Connects to `127.0.0.1` and turns on `TCP_NODELAY`.

### `Receiver.run(model, number, pieces, layout)`

Asks for one frame and processes it. Returns the answer as a numpy array, and a dict with `latency_ms`, `arrival_ms` and `packing_ms`. What each covers is in [Timing](../timing.md#what-the-clock-covers).

1. Start the clock and send the request.
2. For each piece: wait until it is complete, note the time, and record its work. With more than one piece, start that work now.
3. Record the whole-frame work, compute the answer, and stop the clock.
4. Read the trailer.

Raises `ConnectionError` if the connection closes before the last byte. It has no time limit.
