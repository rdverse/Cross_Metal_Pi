import socket
import threading

import numpy as np
import pytest

from tilebench.frames import PIECES, cut, make_frame, pack
from tilebench import receiver, sender
from tilebench.receiver import SMALL_WIDTH, WORK, Model, Receiver
from tilebench.run import close_enough


@pytest.fixture(scope="module", params=WORK.values(), ids=WORK.keys())
def model(request):
    return Model(request.param, SMALL_WIDTH)


def run(model, pieces, layout):
    return np.array(model.whole_frame([model.per_piece(piece, layout) for piece in pieces]))


@pytest.mark.parametrize("count", [PIECES[0], PIECES[3], PIECES[-1]])
def test_every_way_of_sending_gives_the_same_answer(model, count):
    frame = make_frame(1)
    reference = model.answer(frame)
    bands = cut(frame, count)
    assert close_enough(run(model, bands, "rows"), reference)
    assert close_enough(run(model, [pack(band) for band in bands], "patches"), reference)


def test_mistakes_change_the_answer(model):
    frame = make_frame(1)
    reference = model.answer(frame)
    bands = cut(frame, 17)
    assert not close_enough(run(model, [bands[1], bands[0], *bands[2:]], "rows"), reference)
    assert not close_enough(run(model, bands, "patches"), reference), "rows were read as patches"
    assert not close_enough(model.answer(make_frame(2)), reference)


def test_answers_are_finite(model):
    assert np.isfinite(model.answer(make_frame(1))).all()


def test_a_connection_lost_in_the_middle_of_a_frame_is_an_error(model):
    def send_half(server):
        connection, _ = server.accept()
        with connection:
            connection.recv(64)
            connection.sendall(make_frame(1)[:500])

    with socket.create_server(("127.0.0.1", 0)) as server:
        thread = threading.Thread(target=send_half, args=(server,))
        thread.start()
        with pytest.raises(ConnectionError, match="closed after 0 of 1 pieces of frame 1"):
            Receiver("test", server.getsockname()).run(model, 1, 1, "rows")
        thread.join()


def test_a_sender_that_goes_silent_is_an_error(model, monkeypatch):
    monkeypatch.setattr(receiver, "STALL_LIMIT", 0.3)
    with socket.create_server(("127.0.0.1", 0)) as server:
        one = Receiver("test", server.getsockname())
        connection, _ = server.accept()
        with connection:
            connection.sendall(make_frame(1)[:600])  # the first of two pieces is 544 rows
            with pytest.raises(TimeoutError, match="test: nothing moved for 0.3 seconds after 1 of 2 pieces"):
                one.run(model, 1, 2, "rows")


def test_a_camera_that_cannot_be_reached_is_named():
    with socket.create_server(("127.0.0.1", 0)) as server:
        free = server.getsockname()
    with pytest.raises(ConnectionError, match=f"test: cannot connect to 127.0.0.1:{free[1]}"):
        Receiver("test", free)


@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning")
def test_a_request_the_sender_cannot_serve_closes_the_connection(model):
    with socket.create_server(("127.0.0.1", 0)) as server:
        one = Receiver("test", server.getsockname())
        connection, _ = server.accept()
        thread = threading.Thread(target=sender.serve_requests, args=(connection, [make_frame(1)]))
        thread.start()
        with pytest.raises(ConnectionError, match="closed after 0 of 3 pieces"):
            one.run(model, 1, 3, "rows")
        thread.join()
