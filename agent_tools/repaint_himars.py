"""Repaint the HIMARS model with procedural camouflage and repair its UVs.

    python agent_tools/repaint_himars.py SCHEME OUTPUT_FOLDER

SCHEME is woodland, olive or desert. Writes himars.mesh and himars_diffuse.png.
The hull gets one flat projection per side, so paint keeps the same scale on every
face. Colours are sampled in 3D at the visible surface, so patches wrap over edges.
The bottom eighth of the texture keeps the eight flat swatches used by other parts.
Convert the PNG to DXT1 with mipmaps before installing it.
"""
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from check_mesh_tangents import check

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "agent_tools/model_sources/modern"
SIZE, PIXELS, PAD, PALETTE_V = 2048, 124, 12, .875
PATCH = 2.3  # Typical patch spacing in model units. The truck is 11.3 long.
# Avoid black patches: they stand out too much on the map (user preference).
# Base colour, then patches painted over it as (colour, share of the surface, seed).
SCHEMES = {
    "woodland": ((80, 90, 56), [
        ((103, 108, 71), .20, 14), ((60, 70, 46), .32, 8), ((88, 70, 49), .27, 3),
        ((67, 56, 42), .07, 30)]),
    "olive": ((79, 84, 55), []),
    "desert": ((158, 138, 101), [((112, 84, 58), .30, 3)]),
}
SWATCHES = [(30, 30, 29), (62, 68, 45), (34, 46, 53), (128, 52, 42),
            (196, 198, 176), (240, 218, 150), (18, 20, 19), (222, 120, 42)]


def array(data, key, kind, dtype, width):
    """Return a writable view of the first attribute with this name."""
    marker = b"!" + bytes([len(key)]) + key + kind
    start = data.index(marker) + len(marker)
    count, = struct.unpack_from("<I", data, start)
    return np.frombuffer(data, dtype, count, start + 4).reshape(-1, width)


def field(points, seed, wavelength):
    """Smooth random 3D field built from plane waves, with finer waves on the edges."""
    rng = np.random.default_rng(seed)
    total = np.zeros(points.shape[:-1], np.float32)
    for length, weight in ((wavelength, 1), (wavelength / 2.3, .42), (wavelength / 5.5, .16)):
        for _ in range(40):
            k = rng.normal(size=3)
            k *= 2 * np.pi / length * rng.uniform(.75, 1.25) / np.linalg.norm(k)
            total += weight * np.cos(points @ k.astype(np.float32) + rng.uniform(0, 2 * np.pi))
    return total


def main(scheme, out):
    base, patches = SCHEMES[scheme]
    data = bytearray((MODEL / "himars.mesh").read_bytes())
    p, n = array(data, b"p", b"f", "<f4", 3), array(data, b"n", b"f", "<f4", 3)
    ta, uv = array(data, b"ta", b"f", "<f4", 4), array(data, b"u0", b"f", "<f4", 2)
    tri = array(data, b"tri", b"i", "<i4", 3)
    hull = tri[uv[tri[:, 0], 1] < PALETTE_V]
    corners = p[hull]
    lo, hi = corners.min((0, 1)), corners.max((0, 1))
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normal *= np.sign((normal * n[hull].mean(1)).sum(1, keepdims=True))
    # Triangles that share a vertex must share a projection, or the paint would shear.
    links = coo_matrix((np.ones(hull.size), (hull.ravel(), np.repeat(hull[:, :1], 3, 1).ravel())),
                       (len(p), len(p)))
    group = connected_components(links, directed=False)[1][hull[:, 0]]
    total = np.zeros((group.max() + 1, 3))
    np.add.at(total, group, normal)
    spread = np.abs(normal).max(1) > 1e-9
    direction = normal / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    normal = total[group]
    axis = np.abs(normal).argmax(1)
    positive = np.take_along_axis(normal, axis[:, None], 1)[:, 0] > 0
    facing = np.take_along_axis(np.abs(direction), axis[:, None], 1)[:, 0]
    print(len(np.unique(group)), "paint islands,", (spread & (facing < .5)).sum(), "faces over 60 degrees off")

    # Find which way the exporter measures handedness before replacing the UVs.
    def frame(faces):
        e1, e2 = p[faces[:, 1]] - p[faces[:, 0]], p[faces[:, 2]] - p[faces[:, 0]]
        d1, d2 = uv[faces[:, 1]] - uv[faces[:, 0]], uv[faces[:, 2]] - uv[faces[:, 0]]
        det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
        s = np.sign(det)[:, None]
        t = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * s
        b = (e2 * d1[:, :1] - e1 * d2[:, :1]) * s
        return t, b, np.abs(det) > 1e-12

    def hand(faces):
        t, b, good = frame(faces)
        return np.sign((np.cross(n[faces[:, 0]], t) * b).sum(1)), t, good

    sign, _, good = hand(hull)
    convention = np.sign((sign * ta[hull[:, 0], 3])[good].sum())

    # Layout: both sides and the roof stacked, front and rear beside them.
    xs, ys, zs = (hi - lo) * PIXELS
    charts = [  # selected faces, horizontal axis, vertical axis, depth axis, side, x, y
        ((axis == 0) & positive, 2, 1, 0, 1, PAD, PAD),
        ((axis == 0) & ~positive, 2, 1, 0, -1, PAD, 2 * PAD + ys),
        (axis == 1, 2, 0, 1, 1, PAD, 3 * PAD + 2 * ys),
        ((axis == 2) & ~positive, 0, 1, 2, -1, 2 * PAD + zs, PAD),
        ((axis == 2) & positive, 0, 1, 2, 1, 2 * PAD + zs, 2 * PAD + ys),
    ]
    limit = int(SIZE * PALETTE_V)
    assert 4 * PAD + 2 * ys + xs <= limit and 3 * PAD + zs + xs <= SIZE, "Atlas overflow"
    image = np.zeros((SIZE, SIZE, 3), np.float32)
    points = np.zeros((SIZE, SIZE, 3), np.float32)
    covered = np.zeros((SIZE, SIZE), bool)
    shade = np.ones((SIZE, SIZE), np.float32)
    for chosen, h, v, d, side, x0, y0 in charts:
        faces = hull[chosen]
        px = np.stack([x0 + (p[faces][..., h] - lo[h]) * PIXELS,
                       y0 + (hi[v] - p[faces][..., v]) * PIXELS], -1)
        uv[faces] = px / SIZE
        depth = np.full((SIZE, SIZE), -np.inf, np.float32)
        for q, z in zip(px, p[faces][..., d] * side):
            a, b = np.floor(q.min(0)).astype(int), np.ceil(q.max(0)).astype(int) + 1
            gx, gy = np.meshgrid(np.arange(a[0], b[0]) + .5, np.arange(a[1], b[1]) + .5)
            e1, e2 = q[1] - q[0], q[2] - q[0]
            det = e1[0] * e2[1] - e1[1] * e2[0]
            if abs(det) < 1e-6:
                continue
            w1 = ((gx - q[0, 0]) * e2[1] - (gy - q[0, 1]) * e2[0]) / det
            w2 = ((gy - q[0, 1]) * e1[0] - (gx - q[0, 0]) * e1[1]) / det
            inside = (w1 >= -.02) & (w2 >= -.02) & (w1 + w2 <= 1.02)
            value = np.where(inside, z[0] + w1 * (z[1] - z[0]) + w2 * (z[2] - z[0]), -np.inf)
            area = depth[a[1]:b[1], a[0]:b[0]]
            np.maximum(area, value, out=area)
        # Extend each chart past its outline so mipmaps never pick up the background.
        w, t = hi[h] - lo[h], hi[v] - lo[v]
        rows = slice(int(y0) - PAD // 2, int(y0 + t * PIXELS) + PAD // 2)
        cols = slice(int(x0) - PAD // 2, int(x0 + w * PIXELS) + PAD // 2)
        local = depth[rows, cols]
        mask = np.isfinite(local)
        near = distance_transform_edt(~mask, return_distances=False, return_indices=True)
        local = local[tuple(near)]
        gy, gx = np.mgrid[rows, cols] + .5
        block = np.empty(local.shape + (3,), np.float32)
        block[..., h] = lo[h] + (gx - x0) / PIXELS
        block[..., v] = hi[v] - (gy - y0) / PIXELS
        block[..., d] = local * side
        points[rows, cols] = block
        covered[rows, cols] = True
        # Darken recesses and catch light on raised edges.
        relief = np.clip(local - gaussian_filter(local, 7), -.12, .08)
        shade[rows, cols] = 1 + relief * 1.6

    sample = points[covered]
    colour = np.tile(np.array(base, np.float32), (len(sample), 1))
    for tone, share, seed in patches:
        value = field(sample, seed, PATCH)
        edge = np.quantile(value, 1 - share)
        blend = np.clip((value - edge) / .35 + .5, 0, 1)[:, None]
        colour += (np.array(tone, np.float32) - colour) * blend
    # Light fading, plus road dust low on the hull.
    colour *= 1 + .022 * np.clip(field(sample, 21, 1.3) / 5, -2, 2)[:, None]
    dust = np.clip((1.7 - sample[:, 1]) / 1.7, 0, 1)[:, None] * .22
    colour += (np.array((112, 98, 72), np.float32) - colour) * dust
    image[:] = base
    image[covered] = colour * shade[covered][:, None]
    swatches = list(SWATCHES)
    swatches[1] = tuple(int(c * .8) for c in base)  # Wheel hubs follow the hull.
    for index, tone in enumerate(swatches):
        image[limit:, index * SIZE // 8:(index + 1) * SIZE // 8] = tone

    sign, tangent, good = hand(hull)
    normals = n[hull]
    tangent = np.repeat(tangent[:, None], 3, 1)
    tangent -= normals * (tangent * normals).sum(-1, keepdims=True)
    length = np.linalg.norm(tangent, axis=-1, keepdims=True)
    fine = (length[..., 0] > 1e-9) & good[:, None]
    ta[hull[fine], :3] = (tangent / np.maximum(length, 1e-12))[fine]
    ta[hull[fine], 3] = np.repeat((sign * convention)[:, None], 3, 1)[fine]

    out.mkdir(parents=True, exist_ok=True)
    (out / "himars.mesh").write_bytes(data)
    assert check(out / "himars.mesh", True)
    Image.fromarray(image.clip(0, 255).round().astype(np.uint8)).save(out / "himars_diffuse.png")
    print("Wrote", scheme, "to", out)


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
