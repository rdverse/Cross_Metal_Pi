# The model

A small vision transformer made for timing. Its weights are random, so its answers mean nothing. The code is [`Model`](reference/receiver.md#class-model).

It has two halves. **Per-piece work** needs only one piece, so it can overlap the transfer. **Whole-frame work** has to wait for the last piece. Tiles can only save time in the first half.

## Shapes, step by step

For one piece with `P` patches, with the full-size model. `P` is 8160 divided by the number of pieces.

| Step | Shape after it | What happens |
|---|---|---|
| **Per piece** | | |
| Input, `rows` | `(rows, 1920)` or flat, bytes | Same bytes either way |
| Split and turn, `rows` only | `(rows/16, 120, 16, 16)` | Collects each patch's pixels. `patches` arrives like this |
| Flatten and scale | `(P, 256)`, 32-bit floats | Bytes 0 to 255 become 0 to 1 |
| Embed | `(P, 192)` | Times a 256x192 matrix |
| Layers, 0 or 2 | `(P, 192)` | `x + mlp(x)`, each patch on its own |
| **Whole frame** | | |
| Join the pieces | `(8160, 192)` | In order of arrival, which is top to bottom |
| Group 4x4 patches | `(17, 30, 4, 4, 192)` | 17 x 30 groups |
| Merge | `(510, 384)` | Each group's 3072 numbers times a 3072x384 matrix |
| Blocks, 4 | `(510, 384)` | Attention over all 510 tokens, then an MLP |
| Head | `(510, 16)` | 16 numbers for each place in the frame |

There is one answer for each of the 510 places instead of one average, so pieces in the wrong order change the result.

## Inside a block

1. Normalize, then multiply by a 384x1152 matrix. Split that in three: queries, keys and values, each `(510, 384)`.
2. Reshape each to `(1, 6, 510, 64)`: 6 heads of 64 numbers.
3. Attention: every token takes a weighted mix of all 510. The scale is `1 / sqrt(64)`, and there is no mask.
4. Put the heads back together, multiply by a 384x384 matrix, and add to the input.
5. Add `mlp(x)`.

`mlp(x)` is: normalize, multiply up to 4 times the width, replace negatives with 0, multiply back down.

`normalize` gives each row an average of 0 and a spread of 1. It has no weights. No layer has a bias. There is no position information: a token knows its place only by its row in the output.

## Weights

Each matrix is drawn from a normal distribution and divided by the square root of its input size, which keeps values from growing layer by layer. All keys come from seed 0, so a model is the same on every run with the same MLX version. The keys are used in order, so `light` and `heavy` share only their embedding.

```python
>>> from mlx.utils import tree_flatten
>>> from tilebench.receiver import SMALL_WIDTH, WORK, Model
>>> def count(model):
...     return sum(w.size for _, w in tree_flatten([model.embed, model.layers, model.merge, model.blocks, model.head]))
>>> for work, layers in WORK.items():
...     print(f"{work}: {count(Model(layers)):,} weights, or {count(Model(layers, SMALL_WIDTH)):,} with --quick")
light: 8,312,832 weights, or 135,936 with --quick
heavy: 8,902,656 weights, or 145,152 with --quick
```

## How much work it is

Operations for one frame, counting a multiply and an add as two. Normalizing, softmax and moving data are left out.

```python
>>> patches, tokens, w, t = 8160, 510, 192, 384
>>> embed = 2 * patches * 256 * w
>>> layer = 2 * patches * 8 * w**2
>>> merge_and_head = 2 * tokens * (16 * w * t + t * 16)
>>> block = 2 * tokens * 12 * t**2 + 2 * 2 * tokens**2 * t
>>> print(f"early, light: {embed / 1e9:.1f} billion")
early, light: 0.8 billion
>>> print(f"early, heavy: {(embed + 2 * layer) / 1e9:.1f} billion")
early, heavy: 10.4 billion
>>> print(f"whole frame:  {(merge_and_head + 4 * block) / 1e9:.1f} billion")
whole frame:  10.0 billion
```

[Research](../specs/001-tile-stream-test/research.md#1-tiles-only-save-the-work-that-overlaps-the-transfer) uses these to predict which cases can gain.

## When the GPU really starts

MLX is [lazy](https://ml-explore.github.io/mlx/build/html/usage/lazy_evaluation.html): each line above only records what to do.

| Pieces | What starts the work |
|---|---|
| More than 1 | `mx.async_eval` after each piece. It hands over the work and returns, so Python can go back to the socket |
| 1 | Nothing until `mx.eval` on the final answer. There is nothing to overlap |

`mx.eval` on the answer runs what is left and waits for it. Each piece is one more hand-over to the GPU, so 68 pieces cost 68 of them. Whether that cost eats the gain is what step 1 measures.

Without an Apple GPU, MLX runs the same steps on the processor. The answers can be checked there. The timings say nothing about a Mac.
