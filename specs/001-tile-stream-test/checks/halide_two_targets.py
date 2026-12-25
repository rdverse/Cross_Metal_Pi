"""Can one Halide program be built for both a Raspberry Pi and a Mac GPU?

    uv run --no-project --with halide==22.1.0 --with numpy python halide_two_targets.py

It turns color into grayscale, blurs it and packs 16x16 patches. The answer is
checked on the machine that runs this. The two builds are made, not run.
"""

import tempfile
from pathlib import Path

import halide as hl
import numpy as np

WIDTH, HEIGHT, PATCH = 1920, 1088, 16
PATCH_COLS, PATCH_ROWS = WIDTH // PATCH, HEIGHT // PATCH


def pipeline():
    image = hl.ImageParam(hl.UInt(8), 3, "image")
    x, y, pixel, patch = hl.vars("x y pixel patch")
    edge = hl.BoundaryConditions.repeat_edge(image)
    gray, across, blur, packed = (hl.Func(name) for name in ("gray", "across", "blur", "packed"))
    gray[x, y] = hl.u16(
        (hl.u32(77) * edge[x, y, 0] + hl.u32(150) * edge[x, y, 1] + hl.u32(29) * edge[x, y, 2]) >> 8
    )
    across[x, y] = gray[x - 1, y] + 2 * gray[x, y] + gray[x + 1, y]
    blur[x, y] = hl.u8((across[x, y - 1] + 2 * across[x, y] + across[x, y + 1] + 8) >> 4)
    packed[pixel, patch] = blur[
        (patch % PATCH_COLS) * PATCH + pixel % PATCH, (patch // PATCH_COLS) * PATCH + pixel // PATCH
    ]
    return image, packed, pixel, patch


def reference(rgb):
    """The same steps in plain numpy. rgb is (color, y, x)."""
    red, green, blue = rgb.astype(np.uint32)
    gray = np.pad((77 * red + 150 * green + 29 * blue) >> 8, 1, mode="edge")
    across = gray[:, :-2] + 2 * gray[:, 1:-1] + gray[:, 2:]
    blur = ((across[:-2] + 2 * across[1:-1] + across[2:] + 8) >> 4).astype(np.uint8)
    return blur.reshape(PATCH_ROWS, PATCH, PATCH_COLS, PATCH).transpose(0, 2, 1, 3).reshape(-1, PATCH**2)


rgb = np.random.default_rng(0).integers(0, 256, (3, HEIGHT, WIDTH), dtype=np.uint8)
image, packed, _, _ = pipeline()
image.set(hl.Buffer(rgb))
answer = np.array(packed.realize([PATCH * PATCH, PATCH_COLS * PATCH_ROWS]))
assert np.array_equal(answer, reference(rgb)), "Halide and numpy disagree"
print("Same answer as numpy on this machine")

with tempfile.TemporaryDirectory() as folder:
    for name, magic, marker in (
        ("arm-64-linux", b"\x7fELF", b""),
        ("arm-64-macos-metal", b"\xcf\xfa\xed\xfe", b"kernel void"),
    ):
        image, packed, pixel, patch = pipeline()
        if "metal" in name:
            packed.gpu_tile(pixel, patch, *hl.vars("pixel_in patch_in"), 64, 8)
        else:
            packed.parallel(patch, PATCH_COLS).vectorize(pixel, 16)
        path = Path(folder) / f"{name}.o"
        packed.compile_to_object(str(path), [image], "pack_patches", hl.Target(name))
        built = path.read_bytes()
        assert built.startswith(magic) and marker in built, f"unexpected output for {name}"
        print(f"Built for {name}: {len(built):,} bytes")
