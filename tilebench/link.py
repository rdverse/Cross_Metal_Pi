"""A slowed cable: passes bytes from the sender to the receiver at a set speed.

It is a separate process because it keeps one CPU core busy while it waits for
the exact moment to pass on each chunk. It models speed only, not the small
fixed delay, lost packets or changing speed of a real network.
"""

import select
import socket
import sys
import threading
import time

CHUNK = 16 * 1024
SPIN = 0.002  # sleeping can overshoot by a millisecond or more, so finish by spinning


def wait_until(moment):
    remaining = moment - time.perf_counter()
    if remaining > SPIN:
        time.sleep(remaining - SPIN)
    while time.perf_counter() < moment:
        pass


def forward(source, target):
    """Pass requests back to the sender at full speed."""
    while data := source.recv(CHUNK):
        target.sendall(data)
    target.shutdown(socket.SHUT_WR)


def forward_slowly(source, target, bytes_per_second):
    """Give every chunk the time it would spend on the cable.

    When the next chunk is already waiting, its time starts where the last one
    ended, so the work of passing chunks on does not slow the cable down. The
    clock only restarts after the cable has been idle.
    """
    buffer = memoryview(bytearray(CHUNK))
    free_at = 0.0
    while True:
        waiting = select.select([source], [], [], 0)[0]
        count = source.recv_into(buffer)
        if count == 0:
            return
        if not waiting:
            free_at = max(free_at, time.perf_counter())
        free_at += count / bytes_per_second
        wait_until(free_at)
        target.sendall(buffer[:count])


def main(sender_port, bytes_per_second):
    with socket.create_server(("127.0.0.1", 0)) as server:
        print(server.getsockname()[1], flush=True)
        receiver, _ = server.accept()
    sender = socket.create_connection(("127.0.0.1", sender_port))
    for end in (receiver, sender):
        end.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    threading.Thread(target=forward, args=(receiver, sender), daemon=True).start()
    forward_slowly(sender, receiver, bytes_per_second)


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]), float(sys.argv[2])))
