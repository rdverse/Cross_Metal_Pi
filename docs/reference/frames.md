# `tilebench/frames.py`

The test frame, how it is cut and packed, and the messages. Everything here also has to run on a Raspberry Pi, so it uses only numpy. The formats are explained in [Protocol](../protocol.md).

| Constant | Value | Meaning |
|---|---|---|
| `WIDTH` | `1920` | Pixels in a row |
| `HEIGHT` | `1088` | Rows. 1080 rounded up to whole patches |
| `PATCH` | `16` | Side of a patch, in pixels |
| `PATCH_ROWS` | `HEIGHT // PATCH` | 68 |
| `PATCH_COLS` | `WIDTH // PATCH` | 120 |
| `FRAME_BYTES` | `WIDTH * HEIGHT` | 2,088,960 |
| `LAYOUTS` | `('rows', 'patches')` | A layout's place here is its number in a request |
| `PIECES` | `(1, 2, 4, 17, 34, 68)` | Allowed cuts. Each divides `PATCH_ROWS` |
| `REQUEST` | `struct.Struct('!IHB')` | Request format, 7 bytes |
| `TRAILER` | `struct.Struct('!d')` | Trailer format, 8 bytes |

### `make_frame(number)`

Returns a `(1088, 1920)` array of random bytes. `number` is the seed, so the same number always gives the same frame. That lets the GPU process make the reference answer without receiving a frame.

### `cut(frame, pieces)`

Returns a list of `pieces` equal bands, top to bottom. They are views: no pixels are copied. Raises `ValueError` if `pieces` is not in `PIECES`.

### `pack(band)`

Takes a band of whole patch rows and returns a new `(patches, 256)` array in which each row is one patch.

1. View the band as `(patch rows, 16, 120, 16)`: patch row, row inside the patch, patch column, column inside the patch.
2. Swap the middle two, so that both patch numbers come first.
3. Flatten to 256 pixels a patch and copy, which gives one unbroken block that a socket can send.

### `receive_exactly(sock, buffer)`

Fills `buffer` from the socket, straight into its memory. One read can return fewer bytes than asked for, so it repeats until the buffer is full.

Returns `True` when full. Returns `False` if the other side closed first, also when part of the buffer is already filled: the caller cannot tell a clean end from a cut-off message. The sender takes it as "no more requests", and the receiver as an error.
