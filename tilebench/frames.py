"""The test frame, how it is cut into pieces, and the messages between machines.

Only numpy is used here, because the sender has to run on a Raspberry Pi.
"""

import struct

import numpy as np

WIDTH, HEIGHT, PATCH = 1920, 1088, 16
PATCH_ROWS, PATCH_COLS = HEIGHT // PATCH, WIDTH // PATCH
FRAME_BYTES = WIDTH * HEIGHT

LAYOUTS = ("rows", "patches")
PIECES = (1, 2, 4, 17, 34, 68)  # each divides the 68 rows of patches

REQUEST = struct.Struct("!IHB")  # frame number, pieces, layout index
TRAILER = struct.Struct("!d")  # seconds the sender spent packing


def make_frame(number):
    """A grayscale frame that is different for every number."""
    return np.random.default_rng(number).integers(0, 256, (HEIGHT, WIDTH), dtype=np.uint8)


def cut(frame, pieces):
    """Cut a frame into equal horizontal bands, top to bottom."""
    if pieces not in PIECES:
        raise ValueError(f"pieces must be one of {PIECES}, not {pieces}")
    rows = HEIGHT // pieces
    return [frame[top : top + rows] for top in range(0, HEIGHT, rows)]


def pack(band):
    """Reorder a band so that the 256 pixels of each 16x16 patch sit together."""
    patches = band.reshape(-1, PATCH, PATCH_COLS, PATCH).transpose(0, 2, 1, 3)
    return patches.reshape(-1, PATCH * PATCH).copy()


def receive_exactly(sock, buffer):
    """Fill buffer from the socket. Returns False if the other side has closed."""
    view = memoryview(buffer).cast("B")
    while view:
        count = sock.recv_into(view)
        if count == 0:
            return False
        view = view[count:]
    return True
