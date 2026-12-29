"""Rebuild the Akatsiya's tracks, which simplification had pinched to a point at both ends.

Each new track is a closed belt round the sprocket, road wheels and idler, as wide as the old one.
Edits agent_tools/model_sources/modern/akatsiya.mesh in place and does nothing when that is already done.

    python agent_tools/fix_akatsiya_tracks.py
"""
import numpy as np
from scipy.spatial import ConvexHull

import soldier_parts as S
import vehicle_camo as V

# Centre z, centre y and radius of the end and outermost road wheels on each side.
WHEELS = ((-5.30, 1.33, .54), (5.33, 1.33, .54), (-4.10, .71, .59), (3.91, .71, .59))
INNER, OUTER, THICK = 1.49, 2.38, .11
DARK = (.9995, .0005)  # The texture corner that the old track also used.


def belt(side):
    angle = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    ring = np.c_[np.cos(angle), np.sin(angle)]
    inside = np.vstack([ring * r + (z, y) for z, y, r in WHEELS])
    outside = np.vstack([ring * (r + THICK) + (z, y) for z, y, r in WHEELS])
    loop = ConvexHull(outside).vertices
    loop = np.r_[loop, loop[:1]]

    def edge(points, x):
        return np.c_[np.full(len(loop), x * side), points[loop, 1], points[loop, 0]]

    corners = [edge(outside, INNER), edge(outside, OUTER), edge(inside, OUTER), edge(inside, INNER)]
    pieces = []
    for k in range(4):
        sheet = np.stack([corners[k], corners[(k + 1) % 4]])
        uv = np.tile(np.array(DARK), (2, len(loop), 1))
        p, uv, tri = S.grid(sheet, uv)
        # Every face must point away from the middle of the belt's cross-section nearby.
        core = np.stack(corners).mean(0)
        e = p[tri]
        normal = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
        away = e.mean(1) - core[(tri % len(loop)).min(1)]
        flip = (normal * away).sum(1) < 0
        tri[flip] = tri[flip][:, ::-1]
        pieces.append((p, uv, tri))
    return S.join(pieces)


def main():
    path = V.SOURCES / "modern/akatsiya.mesh"
    data, a = V.read_mesh(path)
    part = V.parts(a["p"], a["tri"])
    old = []
    for k in range(part.max() + 1):
        q = a["p"][a["tri"][part == k]].reshape(-1, 3)
        low, high = q.min(0), q.max(0)
        wide = min(abs(low[0]), abs(high[0])) > INNER - .02 and max(abs(low[0]), abs(high[0])) < OUTER + .02
        if wide and high[2] - low[2] > 4 and high[1] < 2:
            old.append(k)
    if len(old) == 2 and all((part == k).sum() > 100 for k in old):
        print("The tracks are already rebuilt")
        return
    assert len(old) == 6, f"Expected two lower wedges and four upper strips, found {old}"
    rule = S.winding(a)
    a = S.keep(a, ~np.isin(part, old))
    for side in (-1, 1):
        new = belt(side)
        if rule < 0:
            new["tri"] = new["tri"][:, ::-1]
        count = len(new["p"])
        new["ix"] = np.tile([0, -1, -1, -1], (count, 1))
        new["w"] = np.tile([1., 0, 0, 0], (count, 1))
        # One flat colour has no texture direction, so run the tangent across the belt.
        across = np.tile([1., 0, 0], (count, 1))
        flat = np.abs(new["n"][:, 0]) > .7
        across[flat] = (0, 0, 1)
        across -= new["n"] * (across * new["n"]).sum(1, keepdims=True)
        new["ta"] = np.c_[S.unit(across), np.ones(count)]
        a = S.append(a, new)
    V.write_mesh(path, data, {k: v.astype(np.int32 if k in ("tri", "ix") else np.float32) for k, v in a.items()}, "akatsiya_diffuse.dds")
    print(f"Rebuilt both tracks: {len(a['tri'])} triangles")


if __name__ == "__main__":
    main()
