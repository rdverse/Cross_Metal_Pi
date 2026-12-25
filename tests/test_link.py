import socket
import subprocess
import sys
import threading
import time

import pytest

from tilebench.frames import make_frame, receive_exactly


@pytest.mark.parametrize("speed", [117e6, 25e6])
def test_bytes_arrive_unchanged_and_at_the_set_speed(speed):
    frame = make_frame(1)
    with socket.create_server(("127.0.0.1", 0)) as server:
        command = [sys.executable, "-m", "tilebench.link", str(server.getsockname()[1]), str(speed)]
        link = subprocess.Popen(command, stdout=subprocess.PIPE, text=True)
        try:
            receiver = socket.create_connection(("127.0.0.1", int(link.stdout.readline())))
            sender, _ = server.accept()
            times = []
            for _ in range(10):
                received = bytearray(frame.nbytes)
                thread = threading.Thread(target=sender.sendall, args=(frame,))
                start = time.perf_counter()
                thread.start()
                assert receive_exactly(receiver, received)
                times.append(time.perf_counter() - start)
                thread.join()
                assert received == frame.tobytes()
        finally:
            link.terminate()
            link.wait()
    expected = frame.nbytes / speed
    # Never faster than the cable, and close to it. The best of ten is used because a busy
    # machine can only make a frame slower.
    assert expected * 0.999 < min(times) < expected * 1.05
