"""Remove overlapping armour after UV baking. Requires Shapely 2.1 / GEOS 3.10+."""
from collections import defaultdict

import numpy as np
import shapely as sh


def conflicts(a):
    """Find positive-area overlaps of parallel triangles sharing a rigid bone."""
    faces = a["tri"]
    tri = a["p"][faces].astype(float)
    bone = a["ix"][faces, 0]
    assert np.all(a["w"][:, 0] == 1) and np.all(bone == bone[:, :1])
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-15)
    axes = abs(normal).argmax(1)
    for axis in range(3):
        ids = np.flatnonzero(axes == axis)
        flat = np.delete(tri[ids], axis, axis=2)
        polys = sh.polygons(flat)
        i, j = sh.STRtree(polys).query(polys)
        i, j = i[i < j], j[i < j]
        x, y = ids[i], ids[j]
        ok = (bone[x, 0] == bone[y, 0]) & ((normal[x] * normal[y]).sum(1) > .99999)
        i, j = i[ok], j[ok]
        x, y = ids[i], ids[j]
        delta = tri[x, 0] - tri[y, 0]
        ok = np.maximum(abs((delta * normal[x]).sum(1)), abs((delta * normal[y]).sum(1))) < (.003 if axis == 1 else .00035)
        i, j = i[ok], j[ok]
        area = sh.area(sh.intersection(polys[i], polys[j]))
        for k in np.flatnonzero(area > 1e-7):
            yield ids[i[k]], ids[j[k]], axis, polys[i[k]], polys[j[k]]


def repair(a, part, vehicle):
    """Keep smaller fittings over broad plates. Never trim against a moving neighbour."""

    # Identify the embedded Bradley roof and the two thin Akatsiya hatches
    # by bounds, since part numbering changes on the electromagnetic variant.
    p, faces = a["p"], a["tri"]
    lo = np.full((part.max() + 1, 3), np.inf)
    hi = -lo.copy()
    np.minimum.at(lo, part, p[faces].min(1))
    np.maximum.at(hi, part, p[faces].max(1))
    if vehicle == "light_tank":
        roof = np.flatnonzero(np.all(np.abs(hi - [1.43371, 4.35558, 2.68592]) < .001, axis=1))
        assert len(roof) == 1
        ids = np.unique(faces[part == roof[0]])
        top = ids[p[ids, 1] > 4.35]
        assert len(top) and np.allclose(p[top, 1], 4.35558, atol=.0001)
        p[top, 1] -= .012
        return

    hatch = np.flatnonzero((abs(lo[:, 1] - 3.368) < .001) & (abs(hi[:, 1] - 4.193) < .001)
                          & (abs(lo[:, 2] - .60759) < .001) & (abs(hi[:, 2] - 1.45759) < .001))
    assert len(hatch) == 2
    ids = np.unique(faces[np.isin(part, hatch)])
    # Seat the hatch faces flush on the sloped wall before trimming it.
    wall = np.array([[-1.927218, 2.97636], [-1.57250, 4.39905]])
    p[ids, 0] = np.sign(p[ids, 0]) * np.interp(p[ids, 1], wall[:, 1], -wall[:, 0])
    cuts = defaultdict(list)
    axes = {}
    for i, j, axis, p, q in conflicts(a):
        if (part[i], p.area, i) > (part[j], q.area, j):
            i, j, p, q = j, i, q, p
        cuts[i].append(q)
        axes[i] = axis

    tri = a["p"][faces].astype(float)
    # Drop the collapsed hatch rims.
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    keep = ~np.isin(part, hatch) | (np.abs(cross[:, 0]) > .1)
    new = []
    parents = []
    for i, covers in cuts.items():
        xy = np.delete(tri[i], axes[i], axis=1)
        poly = sh.Polygon(xy)
        rest = poly.difference(sh.union_all(covers)).simplify(1e-7)
        keep[i] = False
        if rest.area < 1e-10:
            continue
        pieces = sh.get_parts(sh.constrained_delaunay_triangles(rest))
        corners = sh.get_coordinates(pieces).reshape(-1, 4, 2)[:, :3]
        # Interpolate in the original face, including its UV seams and winding.
        bc = (corners - xy[0]) @ np.linalg.inv(xy[1:] - xy[0])
        weights = np.concatenate([1 - bc.sum(2, keepdims=True), bc], axis=2)
        reverse = np.linalg.det(weights) < 0
        weights[reverse] = weights[reverse, ::-1]
        new.extend(weights)
        parents.extend([i] * len(weights))

    if not new:
        a["tri"] = faces[keep]
        return
    weights = np.array(new)
    assert np.min(weights) > -1e-5
    add = {}
    for key, values in a.items():
        if key == "tri":
            continue
        data = weights @ values[faces[parents]]
        if key in ("ix", "w"):
            data = data.round()
        if key in ("n", "ta"):
            xyz = data[:, :, :3]
            xyz /= np.maximum(np.linalg.norm(xyz, axis=2, keepdims=True), 1e-12)
            if key == "ta":
                data[:, :, 3] = np.sign(data[:, :, 3])
        add[key] = data.astype(values.dtype)

    # Discard zero-width fragments after float32 quantisation.
    t = add["p"].astype(float)
    cross = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    valid = np.linalg.norm(cross, axis=1) > 1e-9
    old, remap = np.unique(faces[keep].ravel(), return_inverse=True)
    # Share vertices within a clipped face without welding UV or skin seams.
    _, pick, index = np.unique(np.column_stack([np.repeat(np.asarray(parents)[valid], 3),
                                               weights[valid].reshape(-1, 3)]),
                               axis=0, return_index=True, return_inverse=True)
    for key, data in add.items():
        a[key] = np.vstack([a[key][old], data[valid].reshape(-1, data.shape[-1])[pick]])
    a["tri"] = np.vstack([remap.reshape(-1, 3), len(old) + index.reshape(-1, 3)]).astype("<i4")
    assert len(a["p"]) < 65536
    assert np.all(np.isfinite(a["p"]))
    # Detect untrimmed plates while allowing tiny float32 edge slivers.
    assert sum(x.intersection(y).area for _, _, _, x, y in conflicts(a)) < .001
