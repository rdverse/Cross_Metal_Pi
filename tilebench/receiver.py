"""The Mac side: a small vision model on the GPU, fed piece by piece.

The weights are random. This tests how long the work takes, not whether a
model is accurate.
"""

import socket
import time

import mlx.core as mx
import numpy as np

from .frames import (
    FRAME_BYTES,
    LAYOUTS,
    PATCH,
    PATCH_COLS,
    PATCH_ROWS,
    REQUEST,
    TRAILER,
    receive_exactly,
)

WORK = {"light": 0, "heavy": 2}  # per-patch layers that can run before the frame is complete
FULL_WIDTH, SMALL_WIDTH = 192, 24  # numbers per patch; the small model is only for checks
STALL_LIMIT = 10  # seconds without a single byte; a whole frame takes 0.08 on the slow link
HEADS, FINAL_BLOCKS, MERGE, OUTPUTS = 6, 4, 4, 16
TOKENS = (PATCH_ROWS // MERGE) * (PATCH_COLS // MERGE)


class Model:
    def __init__(self, layers, width=FULL_WIDTH):
        self.width, token_width = width, 2 * width
        keys = iter(mx.random.split(mx.random.key(0), 64))

        def weights(*shape):
            return mx.random.normal(shape, key=next(keys)) / shape[0] ** 0.5

        def mlp(size):
            return weights(size, 4 * size), weights(4 * size, size)

        self.embed = weights(PATCH * PATCH, width)
        self.layers = [mlp(width) for _ in range(layers)]
        self.merge = weights(MERGE * MERGE * width, token_width)
        self.blocks = [
            (weights(token_width, 3 * token_width), weights(token_width, token_width), mlp(token_width))
            for _ in range(FINAL_BLOCKS)
        ]
        self.head = weights(token_width, OUTPUTS)
        mx.eval(self.embed, self.layers, self.merge, self.blocks, self.head)

    def per_piece(self, piece, layout):
        """Work that needs only this piece, so it can start before the next one arrives."""
        x = mx.array(piece)
        if layout == "rows":
            x = x.reshape(-1, PATCH, PATCH_COLS, PATCH).transpose(0, 2, 1, 3)
        x = x.reshape(-1, PATCH * PATCH).astype(mx.float32) / 255 @ self.embed
        for layer in self.layers:
            x = x + _mlp(x, layer)
        return x

    def whole_frame(self, pieces):
        """Work that needs the complete frame."""
        x = mx.concatenate(pieces).reshape(PATCH_ROWS // MERGE, MERGE, PATCH_COLS // MERGE, MERGE, self.width)
        x = x.transpose(0, 2, 1, 3, 4).reshape(TOKENS, -1) @ self.merge
        for to_heads, from_heads, layer in self.blocks:
            q, k, v = (
                part.reshape(1, TOKENS, HEADS, -1).transpose(0, 2, 1, 3)
                for part in mx.split(_norm(x) @ to_heads, 3, axis=-1)
            )
            seen = mx.fast.scaled_dot_product_attention(q, k, v, scale=q.shape[-1] ** -0.5)
            x = x + seen.transpose(0, 2, 1, 3).reshape(TOKENS, -1) @ from_heads
            x = x + _mlp(x, layer)
        return _norm(x) @ self.head  # one answer per place in the frame, so mixed-up pieces show

    def answer(self, frame):
        """The reference answer, computed from a whole frame with no network."""
        result = self.whole_frame([self.per_piece(frame, "rows")])
        mx.eval(result)
        return np.array(result)


def _norm(x):
    return mx.fast.layer_norm(x, None, None, 1e-5)


def _mlp(x, layer):
    return mx.maximum(_norm(x) @ layer[0], 0) @ layer[1]


class Receiver:
    def __init__(self, name, address):
        self.name = name
        try:
            self.sock = socket.create_connection(address, timeout=STALL_LIMIT)  # also limits every later wait
        except OSError as error:
            raise ConnectionError(f"{name}: cannot connect to {address[0]}:{address[1]} ({error})") from error
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.buffer = np.empty(FRAME_BYTES, dtype=np.uint8)
        self.trailer = bytearray(TRAILER.size)

    def run(self, model, number, pieces, layout):
        """Ask for one frame and process it. Returns the answer and the timings in ms."""
        done = []
        try:
            return self._run(model, number, pieces, layout, done)
        except (TimeoutError, ConnectionError) as error:
            stalled = isinstance(error, TimeoutError)
            problem = f"nothing moved for {STALL_LIMIT} seconds" if stalled else "the connection closed"
            place = f"after {len(done)} of {pieces} pieces of frame {number}, sent as {layout}"
            raise type(error)(f"{self.name}: {problem} {place}") from error

    def _run(self, model, number, pieces, layout, done):
        start = time.perf_counter()
        self.sock.sendall(REQUEST.pack(number, pieces, LAYOUTS.index(layout)))
        for piece in self.buffer.reshape(pieces, -1):
            if not receive_exactly(self.sock, piece):
                raise ConnectionError("the sender closed the connection in the middle of a frame")
            arrived = time.perf_counter()
            done.append(model.per_piece(piece, layout))  # copies the piece, so the buffer is free again
            if pieces > 1:
                mx.async_eval(done[-1])
        result = model.whole_frame(done)
        mx.eval(result)
        end = time.perf_counter()
        if not receive_exactly(self.sock, self.trailer):
            raise ConnectionError("the sender closed the connection before the trailer")
        timings = {
            "latency_ms": (end - start) * 1e3,
            "arrival_ms": (arrived - start) * 1e3,
            "packing_ms": TRAILER.unpack(self.trailer)[0] * 1e3,
        }
        return np.array(result), timings
