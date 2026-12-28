"""Shrink the towed gun while it fires.

The artillery frame's own firing clip (base game) enlarges the gun to 1.5 times its size and centres it.
This writes a copy at the same path in the mod with that size multiplied by FACTOR, which replaces the
base game's clip. Muzzle flash and smoke are attached to the gun, so they shrink and move with it.

    python agent_tools/shrink_firing_artillery.py
"""
import struct
import vehicle_camo as V

FACTOR = 2 / 3
CLIP = "gfx/models/buildings/artillery_frame_attack.anim"


def main():
    data = bytearray((V.GAME / CLIP).read_bytes())
    start = data.index(b"[[artillery\0")
    end = data.index(b"[[", start + 2)
    found = {}
    for at, _, name, kind, offset, count in V.tokens(bytes(data)):
        if start < at < end and kind == "f" and name in "ts":
            values = struct.unpack_from(f"<{count}f", data, offset)
            struct.pack_into(f"<{count}f", data, offset, *(v * FACTOR for v in values))
            found[name] = values
    assert set(found) == {"t", "s"} and abs(found["s"][0] - 1.5) < 1e-4, found
    (V.ROOT / CLIP).write_bytes(data)
    print("Gun size while firing:", found["s"][0], "->", round(found["s"][0] * FACTOR, 3))


if __name__ == "__main__":
    main()
