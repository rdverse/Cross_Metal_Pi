# Protocol and pixel layouts

Everything the processes send each other, byte by byte. The code is in [frames](reference/frames.md).

## The connection

Plain TCP. On one machine it runs on `127.0.0.1`: each receiver has one connection to its link, and that link has one to the sender. With `--camera`, one receiver connects straight to the sender on the other machine. The bytes are the same.

A connection is used for every frame, one request at a time. There is no greeting and no goodbye: closing the socket ends it. The sender also closes it when it gets a request it cannot serve. The receiver gives up after 10 seconds without a byte. The sender has no such limit, because long pauses between requests are normal.

Every socket sets `TCP_NODELAY`, so that a 7-byte request or a small last chunk is sent at once instead of being held back to join later data. The sender also asks for a 4 MiB send buffer. A frame is about 2 MiB, so if the system grants it, the sender can hand over a whole frame without waiting for the link.

## Request: GPU process to camera, 7 bytes

All numbers are big-endian, with no padding.

| Offset | Size | Type | Field |
|---|---|---|---|
| 0 | 4 | unsigned | Frame number. The sender uses it modulo 8 |
| 4 | 2 | unsigned | Number of pieces |
| 6 | 1 | unsigned | Layout: 0 is `rows`, 1 is `patches` |

"Send frame 3 in 17 pieces, as patches":

```python
>>> from tilebench.frames import LAYOUTS, REQUEST, TRAILER
>>> REQUEST.pack(3, 17, LAYOUTS.index("patches")).hex(" ")
'00 00 00 03 00 11 01'
```

## Reply: camera to GPU process, 2,088,968 bytes

| Offset | Size | Content |
|---|---|---|
| 0 | 2,088,960 | The pixels, one byte each, piece after piece from top to bottom |
| 2,088,960 | 8 | Trailer: seconds spent packing, as a big-endian 64-bit float. Zero for `rows` |

There are no marks between pieces. The receiver knows each piece's size from its own request. TCP does not keep message borders either, so [`receive_exactly`](reference/frames.md#receive_exactlysock-buffer) reads until a piece is full.

The trailer comes last because the packing time is only known then.

```python
>>> TRAILER.pack(0.0015).hex(" ")  # 1.5 ms
'3f 58 93 74 bc 6a 7e fa'
```

## Pieces

A piece is always full width. The allowed counts all divide the frame's 68 rows of patches, so no patch is ever cut in two. The times are for the link alone, in ms.

```python
>>> from tilebench.frames import FRAME_BYTES, HEIGHT, PATCH, PIECES
>>> for n in PIECES:
...     size = FRAME_BYTES // n
...     print(f"{n:2} pieces: {HEIGHT // n:4} rows, {size // PATCH**2:4} patches, {size:7} bytes,"
...           f" {size / 117e3:6.3f} gigabit, {size / 25e3:6.3f} slow")
 1 pieces: 1088 rows, 8160 patches, 2088960 bytes, 17.854 gigabit, 83.558 slow
 2 pieces:  544 rows, 4080 patches, 1044480 bytes,  8.927 gigabit, 41.779 slow
 4 pieces:  272 rows, 2040 patches,  522240 bytes,  4.464 gigabit, 20.890 slow
17 pieces:   64 rows,  480 patches,  122880 bytes,  1.050 gigabit,  4.915 slow
34 pieces:   32 rows,  240 patches,   61440 bytes,  0.525 gigabit,  2.458 slow
68 pieces:   16 rows,  120 patches,   30720 bytes,  0.263 gigabit,  1.229 slow
```

## Where a pixel sits

Take the pixel in column `x` and row `y` of the frame. Its offset in the reply is:

| Layout | Offset |
|---|---|
| `rows` | `y * 1920 + x` |
| `patches` | `((y // 16) * 120 + x // 16) * 256 + (y % 16) * 16 + x % 16` |

The number of pieces is not in either formula. A piece holds whole rows of patches, so cutting the frame changes when bytes are sent, not their order.

In `rows`, the 16 rows of one patch are 1920 bytes apart. In `patches`, its 256 pixels are side by side:

```text
rows      patch 0 row 0 | patch 1 row 0 | ... | patch 119 row 0 | patch 0 row 1 | ...
patches   patch 0 row 0 | patch 0 row 1 | ... | patch 0 row 15  | patch 1 row 0 | ...
          (each cell is 16 bytes)
```

This checks both formulas against the real code, for a pixel in the middle and every number of pieces:

```python
>>> from tilebench.frames import cut, make_frame, pack
>>> frame, x, y = make_frame(1), 1000, 700
>>> row_offset = y * 1920 + x
>>> patch_offset = ((y // 16) * 120 + x // 16) * 256 + (y % 16) * 16 + x % 16
>>> row_offset, patch_offset
(1345000, 1337032)
>>> for n in PIECES:
...     as_rows = b"".join(band.tobytes() for band in cut(frame, n))
...     as_patches = b"".join(pack(band).tobytes() for band in cut(frame, n))
...     assert as_rows[row_offset] == as_patches[patch_offset] == frame[y, x]
```

## Who copies the pixels

| Step | `rows` | `patches` |
|---|---|---|
| `cut` | No copy: each band is a view of the frame | Same |
| `pack` | Not called | One copy, in the new order |
| Sockets and link | Copied into and out of the kernel on each hop | Same |
| Receiver's buffer | Bytes land in one buffer, reused for every frame | Same |
| `mx.array(piece)` | One copy into memory owned by MLX | Same |
| Ordering for the model | On the GPU, as part of per-piece work | Not needed |

So the two layouts do the same reordering in different places: `rows` on the Mac's GPU, `patches` on the camera's processor.
