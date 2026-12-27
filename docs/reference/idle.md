# `tilebench/idle.py`

A separate check: does the Mac get slower while it waits for data? Run as `python -m tilebench.idle [--quick]`. It needs no other process. The method is in [Timing](../timing.md#the-waiting-check), and how to read it in [Results](../results.md#the-waiting-check).

| Constant | Value | Meaning |
|---|---|---|
| `WAITS` | `(0, 5, 10, 20, 40, 80)` | Waits in ms. A whole frame takes 18 on gigabit and 84 on the slow link |
| `SLOWER` | `0.10` | Smallest loss that counts as slower |
| `WAYS` | `{'asleep': time.sleep, 'processor busy': keep_processor_busy, 'GPU busy': keep_gpu_busy}` | How to spend a wait. Each takes seconds |

### `keep_processor_busy(seconds)`

Checks the clock in a loop, which keeps one core busy and leaves the GPU alone.

### `keep_gpu_busy(seconds)`

Multiplies two 512x512 matrices on the GPU, over and over. It checks the clock only between multiplications, so it can run over by one of them. The processor is partly busy too, since it hands over each one.

### `measure(work, repeats)`

`work` is a function to time. Returns `{(way, wait): [times in ms]}`. Every repeat goes through all 18 combinations in a new order, and runs `work` three times before each wait.

### `explain(typical)`

`typical` is `{(way, wait): median time in ms}`. Returns the sentence to print. It looks only at waits of 0 and 80 ms.

### `main()`

Times the heavy model on a whole frame, prints the median and the middle half for each combination, then the explanation and warnings, and saves an `idle-*.json` file. A full run repeats 30 times, and `--quick` twice with the small model.
