"""Blueprint line drawings of 3D models: outlines, overlaps and hard edges, with no shading.

Used by project_icons.py. Triangles are arrays of (n, 3, 3) with x to the side, y up and z ahead.
"""
import math

import numpy as np
from scipy.ndimage import binary_dilation

SCALE = 5
COLOUR = (226, 230, 232)


# --- Shapes for subjects that have no model -------------------------------------------------------------------
def grid(points, close_u=False, close_v=False):
    """Triangles of a (u, v, 3) sheet of points."""
    a = np.asarray(points, float)
    if close_u:
        a = np.concatenate([a, a[:1]])
    if close_v:
        a = np.concatenate([a, a[:, :1]], 1)
    p, q, r, s = a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]
    return np.concatenate([np.stack([p, q, r], -2).reshape(-1, 3, 3), np.stack([p, r, s], -2).reshape(-1, 3, 3)])


def lathe(profile, sides=48, start=0., sweep=360., axis="y"):
    """Turns (distance along the axis, radius) pairs round an axis. A sweep below 360 cuts the shape open."""
    t = np.radians(np.linspace(start, start + sweep, sides + 1))
    h, r = np.array(profile, float).T
    pts = np.stack([r[:, None] * np.cos(t), np.repeat(h[:, None], sides + 1, 1), r[:, None] * np.sin(t)], -1)
    return turn_axis(grid(pts), axis)


def turn_axis(tri, axis):
    return {"y": tri, "z": tri[..., [0, 2, 1]], "x": tri[..., [1, 0, 2]]}[axis]


def box(centre, size):
    c, s = np.array(centre, float), np.array(size, float) / 2
    v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * s + c
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[v[q[0]], v[q[i]], v[q[i + 1]]] for q in quads for i in (1, 2)])


def tube(path, radius, sides=12, closed=False):
    """A pipe along a list of points."""
    p = np.asarray(path, float)
    ahead = np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    side = np.cross(ahead, (0.13, 1, 0.07))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, ahead)
    t = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = p[:, None] + radius * (np.cos(t)[None, :, None] * side[:, None] + np.sin(t)[None, :, None] * up[:, None])
    return grid(ring, close_u=closed, close_v=True)


def dome(centre, radius, height=None, rings=8, sides=24):
    a = np.linspace(0, np.pi / 2, rings + 1)
    return lathe(np.stack([np.sin(a) * (height or radius), np.cos(a) * radius], -1), sides) + np.array(centre, float)


def moved(tri, scale=1., turn=(0, 0, 0), to=(0, 0, 0)):
    """Scales, turns by degrees about x, y, z in that order, then moves."""
    out = np.asarray(tri, float) * scale
    for k, angle in enumerate(turn):
        if angle:
            c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            i, j = (k + 1) % 3, (k + 2) % 3
            m = np.eye(3)
            m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
            out = out @ m.T
    return out + np.array(to, float)


def centred(tri, length=1.):
    """Middle at the origin and the longest side set to length."""
    lo, hi = tri.min((0, 1)), tri.max((0, 1))
    return (tri - (lo + hi) / 2) * (length / (hi - lo).max())


# --- Drawing --------------------------------------------------------------------------------------------------
def project(tri, azimuth, elevation, roll=0.):
    """Screen x to the right, y down, depth towards the viewer. Azimuth 0 looks at the nose, 90 at the side."""
    a, e = math.radians(azimuth), math.radians(elevation)
    d = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])
    right = np.array([math.cos(a), 0, -math.sin(a)])
    up = np.cross(d, right)
    out = np.stack([tri @ right, -(tri @ up), tri @ d], -1)
    if roll:
        c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
        x, y = out[..., 0].copy(), out[..., 1].copy()
        out[..., 0], out[..., 1] = c * x - s * y, s * x + c * y
    return out


def raster(q, w, h):
    depth, face = np.full((h, w), -1e9), np.full((h, w), -1)
    lo = np.floor(q[..., :2].min(1)).astype(int).clip(0)
    hi = np.minimum(np.ceil(q[..., :2].max(1)).astype(int) + 1, (w, h))
    e, f = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
    det = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]
    for i in np.nonzero((hi > lo).all(1) & (np.abs(det) > 1e-9))[0]:
        x0, y0, x1, y1 = lo[i, 0], lo[i, 1], hi[i, 0], hi[i, 1]
        gx = np.arange(x0, x1) + .5 - q[i, 0, 0]
        gy = (np.arange(y0, y1) + .5 - q[i, 0, 1])[:, None]
        a = (gx * f[i, 1] - gy * f[i, 0]) / det[i]
        b = (gy * e[i, 0] - gx * e[i, 1]) / det[i]
        z = q[i, 0, 2] + a * e[i, 2] + b * f[i, 2]
        view = np.s_[y0:y1, x0:x1]
        hit = (a >= -1e-6) & (b >= -1e-6) & (a + b <= 1 + 1e-6) & (z > depth[view])
        depth[view][hit] = z[hit]
        face[view][hit] = i
    return depth, face


def shrink(a):
    h, w = a.shape
    return a.reshape(h // SCALE, SCALE, w // SCALE, SCALE).mean((1, 3))


def strokes(q, size, crease=32., gap=.012, weights=(1.25, .95, .62)):
    """Line strength of projected, already placed triangles (in output pixels). Also returns the solid area.

    weights: outline, overlap and hard edge. crease: angle in degrees. gap: overlap depth, part of the length.
    """
    w, h = size[0] * SCALE, size[1] * SCALE
    q = q * SCALE
    depth, face = raster(q, w, h)
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    n[n[:, 2] < 0] *= -1  # Winding does not matter.
    solid = face >= 0
    normal = n[face] * solid[..., None]
    length = max(np.ptp(q[..., 0]), np.ptp(q[..., 1]))
    outline, overlap, edge = (np.zeros(solid.shape, bool) for _ in range(3))
    for axis in (0, 1):
        before = np.roll(solid, 1, axis)
        outline |= before != solid
        both = before & solid & np.roll(solid, -1, axis)
        bend = np.abs(np.roll(depth, 1, axis) + np.roll(depth, -1, axis) - 2 * depth)
        overlap |= both & (bend > length * gap)
        edge |= both & ((normal * np.roll(normal, 1, axis)).sum(-1) < math.cos(math.radians(crease)))
    out = np.zeros((size[1], size[0]))
    for mark, weight in zip((edge, overlap, outline), weights[::-1]):
        mark[0], mark[:, 0] = False, False
        out = np.maximum(out, shrink(binary_dilation(mark, iterations=1).astype(float)) * weight * SCALE / 3 * .62)
    return out.clip(0, 1), solid
