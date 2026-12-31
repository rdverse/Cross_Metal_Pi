# `tilebench/sender.py`

The camera process. Run as `python -m tilebench.sender [--port PORT]`. It needs only numpy.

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

A number of pieces that is not allowed raises `ValueError` in this thread, and an unknown layout raises `IndexError`. Every way out, also an error, closes the connection, so the other side never waits for a reply that will not come. The thread's error is printed, and other connections go on.

### `main()`

Makes the frames, starts to listen, and prints the port. Without `--port` it uses a free port of `127.0.0.1`, which only this machine can reach. With `--port` it uses that port on every IPv4 address of the machine, so that a Mac on the same network can connect. Then it accepts connections forever and gives each its own thread. The threads are daemons, so they do not keep the process alive.

The frames are made before the port is printed, so making them is never timed.
