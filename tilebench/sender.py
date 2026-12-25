"""The camera side: stands in for the Raspberry Pi and needs only numpy.

It waits for a request, then sends that frame piece by piece. Each piece is
packed just before it is sent, so packing overlaps the transfer as it would on
a real device.
"""

import socket
import sys
import threading
import time

from .frames import FRAME_BYTES, LAYOUTS, REQUEST, TRAILER, cut, make_frame, pack, receive_exactly

FRAMES = 8  # made in advance, so that making them is never timed
SOCKET_BUFFER = 4 * 1024 * 1024


def serve_requests(connection, frames):
    request = bytearray(REQUEST.size)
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
    frames = [make_frame(number) for number in range(FRAMES)]
    assert all(frame.nbytes == FRAME_BYTES for frame in frames)
    with socket.create_server(("127.0.0.1", 0)) as server:
        print(server.getsockname()[1], flush=True)
        while True:
            connection, _ = server.accept()
            connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            connection.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, SOCKET_BUFFER)
            threading.Thread(target=serve_requests, args=(connection, frames), daemon=True).start()


if __name__ == "__main__":
    sys.exit(main())
