import subprocess
import sys

import numpy as np
import pytest

from tilebench.frames import PATCH, PATCH_COLS, PATCH_ROWS, PIECES, cut, make_frame, pack


@pytest.mark.parametrize("pieces", PIECES)
def test_pieces_are_equal_and_rebuild_the_frame(pieces):
    frame = make_frame(1)
    bands = cut(frame, pieces)
    assert len(bands) == pieces
    assert len({band.shape for band in bands}) == 1
    assert np.array_equal(np.concatenate(bands), frame)


def test_an_uneven_cut_is_refused():
    with pytest.raises(ValueError):
        cut(make_frame(1), 3)


def test_packing_puts_each_patch_in_one_row():
    frame = make_frame(1)
    packed = pack(frame)
    assert packed.shape == (PATCH_ROWS * PATCH_COLS, PATCH * PATCH)
    row, column = 5, 7
    patch = frame[row * PATCH : (row + 1) * PATCH, column * PATCH : (column + 1) * PATCH]
    assert np.array_equal(packed[row * PATCH_COLS + column], patch.ravel())


def test_the_sender_does_not_need_mlx():
    code = "import sys; sys.modules['mlx'] = None; import tilebench.sender, tilebench.link"
    subprocess.run([sys.executable, "-c", code], check=True)
