"""Check or repair tangent frames in single-surface binary PDX meshes."""
import argparse
import struct
from pathlib import Path

import numpy as np


def attribute(data, key, width):
    marker = b"!" + bytes([len(key)]) + key + b"f"
    if data.count(marker) != 1:
        raise ValueError(f"Expected one {key!r} attribute")
    start = data.index(marker) + len(marker)
    count, = struct.unpack_from("<I", data, start)
    return np.frombuffer(data, dtype="<f4", count=count, offset=start + 4).reshape(-1, width)


def check(path, repair=False):
    data = bytearray(path.read_bytes())
    if not data.startswith(b"@@b@"):
        raise ValueError("Expected binary PDX data")
    normals = attribute(data, b"n", 3)
    tangent = attribute(data, b"ta", 4)
    if not (np.isfinite(normals).all() and np.isfinite(tangent).all()
            and np.allclose(np.linalg.norm(normals, axis=1), 1, atol=1e-4)
            and np.all(np.abs(tangent[:, 3]) == 1)):
        raise ValueError("Invalid normal, tangent or handedness")
    xyz = tangent[:, :3]
    bad = np.linalg.norm(np.cross(normals, xyz), axis=1) < 0.15
    print(f"{path}: {bad.sum()} degenerate or near-parallel tangents among {len(xyz)} vertices")
    if bad.any() and repair:
        # Project the least aligned coordinate axis onto the tangent plane.
        # Keep the exported winding sign and all other mesh data unchanged.
        n = normals[bad]
        axis = np.eye(3)[np.argmin(np.abs(n), axis=1)]
        projected = axis - n * (axis * n).sum(axis=1, keepdims=True)
        xyz[bad] = projected / np.linalg.norm(projected, axis=1, keepdims=True)
        if not np.all(np.linalg.norm(np.cross(n, xyz[bad]), axis=1) > 0.999):
            raise ValueError("Failed to reconstruct tangent frame")
        path.write_bytes(data)
        return check(path)
    return not bad.any()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    parser.add_argument("--repair", action="store_true")
    args = parser.parse_args()
    raise SystemExit(0 if check(args.mesh, args.repair) else 1)
