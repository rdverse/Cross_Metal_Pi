# `tilebench/link.py`

The slowed cable. Run as `python -m tilebench.link <sender port> <bytes per second>`. It uses only the standard library. How it keeps its speed is explained in [Timing](../timing.md#how-the-slowed-link-keeps-its-speed).

| Constant | Value | Meaning |
|---|---|---|
| `CHUNK` | `16 * 1024` | Most bytes passed on at once |
| `SPIN` | `0.002` | Seconds before the moment at which sleeping stops and checking the clock starts |

### `wait_until(moment)`

Returns at `moment`, a `time.perf_counter()` value, or at once if it has passed. It sleeps until 2 ms before, then loops.

### `forward(source, target)`

Passes requests from the receiver to the sender at full speed. When the receiver closes, it closes the sending half towards the sender, which ends `serve_requests` there.

### `forward_slowly(source, target, bytes_per_second)`

Passes frames from the sender to the receiver, giving each chunk its time on the cable. It reuses one 16 KiB buffer. It returns when the sender closes.

`free_at` holds when the cable is next free. It moves up to the present only if no bytes were waiting before the read.

### `main(sender_port, bytes_per_second)`

1. Listens on a free port, prints it, and accepts one receiver.
2. Connects to the sender and turns on `TCP_NODELAY` on both sockets.
3. Runs `forward` on a daemon thread and `forward_slowly` on the main one.

The process ends when `forward_slowly` returns. That closes the receiver's socket, which is how a dead sender becomes an error in the GPU process.
