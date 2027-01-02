"""Evens out the base game's window frames GFX_tiled_window_1b_border and GFX_tiled_window_2b_border.

    python agent_tools/even_window_border.py      writes both to gfx/interface/tiles/

The frames are 8 pixels wide on the left and top. 2b has 20 on the right and bottom, 1b (rows and cards) only on
the right. Size (190 by 190), corners with their screws and the centre pattern stay, so no .gfx or .gui file changes.
"""
import os
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(os.environ.get("HOI4_ROOT", "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
TILES = "gfx/interface/tiles"
FILES = {"tiled_window_1b_border.dds": False, "tiled_window_2b_border.dds": True}  # Is the bottom thick too?
EDGE = 13  # Shadow, frame and highlight on the thin sides.
INNER_END = 164  # The centre pattern is clean up to here.


def widen(a):
    """Extends the centre pattern over the thick right side, then mirrors the left frame onto it."""
    size, out = a.shape[1], a.copy()
    centre = slice(EDGE + 2, INNER_END)
    need = size - INNER_END
    # Continue the pattern from the place that repeats it best.
    tail = a[centre, INNER_END - 16:INNER_END, :3].astype(int)
    start = min(range(EDGE + 20, INNER_END - need - 1), key=lambda x: abs(a[centre, x - 16:x, :3].astype(int) - tail).sum())
    out[:, INNER_END:] = a[:, start:start + need]
    out[:, size - EDGE:] = a[:, EDGE - 1::-1]
    return out


def even(name, bottom):
    a = np.asarray(Image.open(GAME / TILES / name).convert("RGBA"))
    size, c = a.shape[0], EDGE - 1
    out = widen(a)
    if bottom:
        out = widen(out.transpose(1, 0, 2)).transpose(1, 0, 2)
    for ys in (slice(0, c), slice(size - c, size)):  # The real screws, lit from the same side as before.
        for xs in (slice(0, c), slice(size - c, size)):
            out[ys, xs] = a[ys, xs]
    (ROOT / TILES).mkdir(parents=True, exist_ok=True)
    Image.fromarray(out, "RGBA").save(ROOT / TILES / name)
    left, right = (out[size // 2, s, :3].mean(1) for s in (slice(0, EDGE), slice(None, -EDGE - 1, -1)))
    assert np.allclose(left, right), "the sides still differ"


if __name__ == "__main__":
    for name, bottom in FILES.items():
        even(name, bottom)
