"""The camera side: runs on a Raspberry Pi, or stands in for one. Needs only numpy.

    python -m tilebench.sender                 for this machine only, on a free port
    python -m tilebench.sender --port 7200     for a Mac on the same network

It waits for a request, then sends that frame piece by piece. Each piece is
packed just before it is sent, so packing overlaps the transfer as it would on
a real device.
"""

import argparse
import socket
import sys
import threading
import time

from .frames import FRAME_BYTES, LAYOUTS, REQUEST, TRAILER, cut, make_frame, pack, receive_exactly

FRAMES = 8  # made in advance, so that making them is never timed
SOCKET_BUFFER = 4 * 1024 * 1024


def serve_requests(connection, frames):
    """Answer one receiver. Any error closes the connection, so that the receiver never waits for nothing."""
    request = bytearray(REQUEST.size)
    with connection:
        while receive_exactly(connection, request):
            number, pieces, layout = REQUEST.unpack(request)
            packing = 0.0
            for band in cut(frames[number % len(frames)], pieces):
                if LAYOUTS[layout] == "patches":
                    start = time.perf_counter()
                    band = pack(band)
                    packing += time.perf_counter() - start
                connection.sendall(band)
            connection.sendall(TRAILER.pack(packing))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--port", type=int, help="let other machines connect, on this port")
    port = parser.parse_args().port
    address = ("127.0.0.1", 0) if port is None else ("0.0.0.0", port)

    frames = [make_frame(number) for number in range(FRAMES)]
    assert all(frame.nbytes == FRAME_BYTES for frame in frames)
    with socket.create_server(address) as server:
        print(server.getsockname()[1], flush=True)
        while True:
            connection, _ = server.accept()
            connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            connection.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, SOCKET_BUFFER)
            threading.Thread(target=serve_requests, args=(connection, frames), daemon=True).start()


if __name__ == "__main__":
    sys.exit(main())
