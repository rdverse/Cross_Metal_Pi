import socket
import threading

import numpy as np
import pytest

from tilebench.frames import PIECES, cut, make_frame, pack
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
        with pytest.raises(ConnectionError):
            Receiver(server.getsockname()[1]).run(model, 1, 1, "rows")
        thread.join()
