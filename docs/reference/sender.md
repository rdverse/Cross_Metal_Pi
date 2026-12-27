# `tilebench/sender.py`

The camera process. Run as `python -m tilebench.sender`. It needs only numpy.

| Constant | Value | Meaning |
|---|---|---|
| `FRAMES` | `8` | Frames made at the start. A full run uses numbers 0 to 5 |
| `SOCKET_BUFFER` | `4 * 1024 * 1024` | Send buffer to ask for, about two frames |

### `serve_requests(connection, frames)`

Answers one connection until the other side closes it. For each 7-byte request:

1. Pick `frames[number % len(frames)]` and cut it.
2. For each band, pack it if the layout is `patches`, adding up the time, then send it.
3. Send the trailer with the packing time in seconds.

Packing happens just before each send, so it overlaps the transfer of the piece before, as it would on a real camera.

A number of pieces that is not allowed raises `ValueError` in this thread. The connection stays open, so the other side gets no sign of it. See [the limits](../architecture.md#limits-to-know-before-you-build-on-it).

### `main()`

Makes the frames, listens on a free port of `127.0.0.1`, and prints the port. Then it accepts connections forever and gives each its own thread. The threads are daemons, so they do not keep the process alive.

The frames are made before the port is printed, so making them is never timed.
