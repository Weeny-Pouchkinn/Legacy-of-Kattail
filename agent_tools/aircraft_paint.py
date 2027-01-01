"""Paint the aircraft in shared liveries and the helicopters in the land camouflage, with sheets.

    python agent_tools/aircraft_paint.py all                 prepare, paint, render, sheet
    python agent_tools/aircraft_paint.py paint render sheet  after editing a livery or a rule
    python agent_tools/aircraft_paint.py blimp               icon of the blimp carrier components
    python agent_tools/aircraft_paint.py parts --only f16    list solid parts with their old colour

Built on vehicle_camo.py, see aircraft_paint.md. The installed models are only read.
"""
import argparse
import subprocess
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from scipy.optimize import minimize
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import Delaunay, cKDTree
from scipy.spatial.transform import Rotation

import vehicle_camo as V

# Downloads: file, length in model units, triangles to keep (0 keeps all) and the nose-down turn that
# levels a tilted pose (None for a level one, "west" or "south" for a level one whose nose points to -x or -y in Blender).
IMPORTS = {
    "chinook": ("agent_tools/data/ch47/chinook.glb", 16, 0, None),
    "viking": ("agent_tools/data/s3/viking.glb", 26, 9000, 7.5),
    "zvezda": ("agent_tools/data/spaceship_pak_da_k_tu-1600_zvezda.glb", 29, 12000, "west"),
    "c17": ("agent_tools/data/lowpoly_11_c17a_global_master_iii.glb", 30, 0, "south"),
    "mig31": ("agent_tools/data/mig-31_soviet_interceptor_jet.glb", 30, 0, "south"),
    "f111": ("agent_tools/data/general_dynamics_f-111f_aardvark.glb", 29, 12000, "south"),
}
# Downloads that stand on their wheels. Names of objects to leave out, boxes whose loose parts go (landing gear, ramp, stairs),
# boxes whose smooth surfaces go (doors that share a hinge with the hull), boxes whose open edges get a lid, and a belly lid as rows of place along the hull, half width, height at the edge and in the
# middle. All in the download's own units, with the nose at +z.
CLOSE = {
    "c17": dict(boxes=[((-4.7, -.3, 2.2), (4.7, 2.8, 8.8)), ((-2.6, -.3, -11.3), (2.6, 2.4, -.9)), ((-.9, -.3, 23), (.9, 2.8, 25)), ((-4.7, 0, 20.4), (-2, 2.9, 21.7))],
                doors=[((-5.5, .8, 2.2), (5.5, 1.95, 8.8)), ((-1.6, .9, 21.6), (1.6, 1.9, 25.3)), ((-3.7, .6, 20.5), (-2, 2.1, 21.8))],
                lids=[((-4.6, 1, 2.2), (-2.1, 1.95, 8.8)), ((2.1, 1, 2.2), (4.6, 1.95, 8.8)), ((-.85, 1.1, 21.6), (.85, 2.2, 25.1)), ((-3.1, 1.3, 20.5), (-2, 3.8, 21.7))],
                belly=[(-.85, 2.5, 1.95, 1.44), (-3, 2.42, 2.35, 1.95), (-5, 2.4, 2.72, 2.4), (-7, 2.38, 3.2, 2.9), (-9, 2.32, 3.74, 3.45),
                       (-11, 2.15, 4.25, 4), (-13, 1.85, 4.74, 4.5), (-15.7, 1.4, 5.22, 5.1)]),
    "f111": dict(names="cbu|gbu|gear|nose_gear|pave|hook|cockpit|breake", boxes=[((-1, -1.1, -1), (1, .4, 1.8))],
                 lids=[((-.35, -1, 3.5), (.35, -.6, 6.5))],
                 belly=[(1.75, .76, -.87, -.92), (1.2, .88, -.75, -.91), (.8, .88, -.77, -.9), (.4, .88, -.79, -.89), (0, .88, -.82, -.88), (-.6, .88, -.84, -.86)]),
}
OUTPUT = V.ROOT / "agent_tools/output/aircraft_paint"

# Upper side, underside, nose cone and missile colours. Every plane uses the same ones.
# Normal planes wear the darker grey on the map and the lighter `light` grey in their icons (user decision).
LIVERIES = {
    "normal": dict(label="NORMAL", top=(100, 107, 114), belly=(142, 148, 153), nose=(66, 71, 77), arms=(184, 187, 186)),
    "light": dict(label="LIGHT", top=(149, 147, 142), belly=(196, 193, 187), nose=(94, 93, 90), arms=(212, 210, 204)),
    "nuclear": dict(label="NUCLEAR", top=(88, 108, 128), belly=(164, 176, 184), nose=(66, 78, 92), arms=(196, 198, 196)),
}
# Nuclear marking on both sides: height, position along the hull, radius and least distance from the centre line, on the clearest spot of each plane.
MARKS = {"f16": (5.3, 10, 1.3), "a10": (3.1, 11, 1.5, 4), "f15c": (4.75, 12, 1.2), "b1": (4.2, 10.9, 1.1), "b52": (4.6, 10.85, 1.2),
         "c17": (2, 11.2, 1.1), "mig31": (.9, 11.6, .9), "f111": (.9, 11.6, 1), "viking": (2.4, 10.6, 1.4), "zvezda": (.78, 12.75, .62, 3)}
ICON_LIVERY = {"normal": "light", "nuclear": "nuclear"}
YELLOW, BLACK = (232, 188, 40), (24, 23, 20)
GLASS, METAL, DARK, TYRE, ROTOR = (44, 66, 84), (72, 70, 68), (34, 35, 37), (40, 38, 36), (52, 54, 56)
PANEL_SPACING, PANEL_WIDTH = .085, .0016  # Shares of the length, so every plane reads alike.

SIDE = (-1, 0, .05)
# Icon canvas and the left, right, top and bottom limits of the plane. The helicopters' canvas is 150 by 60.
ICON_SIZE = {"b1": (160, 60), "b52": (170, 60), "zvezda": (160, 60), "c17": (160, 60)}
ICON_CENTRE = 32  # Height of an aircraft's middle on the 60 pixel canvas. It suits the technology box and the production list.
# The arrows of a production line cover everything beyond 67 pixels left of the centre, so long planes reach further right.
ICON_FRAME = {"a10": (10, 140, 3, 54), "viking": (16, 134, 3, 54), "f16": (10, 140, 3, 54), "f15c": (10, 144, 3, 54), "b1": (15, 153, 3, 54), "b52": (20, 162, 3, 56), "zvezda": (15, 153, 3, 54),
              "c17": (18, 150, 3, 56), "mig31": (10, 144, 3, 54), "f111": (10, 144, 3, 54),
              "apache": (10, 141, 3, 56), "chinook": (10, 141, 3, 56)}
AIRCRAFT = {
    "a10": dict(label="Close air support (A-10)", source="modern/a10", tech="CAS1"),
    "viking": dict(label="Naval bomber (S-3 Viking), new", tech="naval_bomber1"),
    "f16": dict(label="Fighter (F-16)", source="modern/f16", tech="fighter1"),
    "f15c": dict(label="In reserve (F-15C)", source="modern/f15c", tech="heavy_fighter1"),
    "b1": dict(label="Strategic bomber (B-1B)", source="modern/b1", tech="tactical_bomber1"),
    "b52": dict(label="In reserve (B-52)", source="modern/b52", tech="strategic_bomber1"),
    "zvezda": dict(label="Atomic Airframe (PAK DA Zvezda), new", tech="tactical_bomber1"),
    "c17": dict(label="Transport plane (C-17)", tech="strategic_bomber1"),
    "mig31": dict(label="Interceptor (MiG-31)", tech="heavy_fighter1"),
    "f111": dict(label="Tactical bomber (F-111F)", tech="tactical_bomber1"),
    "apache": dict(label="Attack helicopter (AH-64)", source="modern/apache", tech="helicopters/attack_helicopter_equipment_1", camo=True),
    "chinook": dict(label="Transport helicopter (CH-47), new", tech="helicopters/transport_helicopter_equipment_1", camo=True),
}
for name, spec in AIRCRAFT.items():
    size = ICON_SIZE.get(name, (150, 60))
    frame = ICON_FRAME.get(name, (3, size[0] - 4, 3, size[1] - 4))
    source = spec.get("source") or V.CACHE / f"{name}_source"
    V.VEHICLES[name] = dict(label=spec["label"], view=SIDE, paint="all", fit_thin=True, detail=.6 if name == "chinook" else 0,
                            smooth=4, size=size[::-1], frame=frame,
                            mesh=source, texture=source if name in IMPORTS else f"{source}_diffuse")
V.VEHICLES["blimp"] = dict(label="Armored Blimp Carrier Components", fit_thin=True, smooth=4, size=(59, 178), frame=(3, 174, 2, 56))


def run_blender(*args):
    run = subprocess.run([str(V.BLENDER), "-b", "--python-exit-code", "1", "-P", str(V.ROOT / "agent_tools/aircraft_paint_blender.py"),
                          "--", *map(str, args)], capture_output=True, text=True, errors="replace")
    if run.returncode:
        raise SystemExit((run.stdout + run.stderr)[-3000:])


def straighten(store, pitch):
    """Turn a levelled model until its left half mirrors its right half."""
    points = store["old_points"]
    sample = points[np.random.default_rng(1).choice(len(points), 3000, replace=False)]

    def gap(v):
        q = Rotation.from_euler("yz", v[:2], degrees=True).apply(sample) + (v[2], 0, 0)
        return np.minimum(cKDTree(q).query(q * (-1, 1, 1))[0], 5).mean()

    starts = [(yaw, roll, 0) for yaw in (-12, -6, 0, 6, 12) for roll in (-3, 3)]
    best = min((minimize(gap, v, method="Nelder-Mead", options=dict(xatol=.02, fatol=1e-4, initial_simplex=[
        v, (v[0] + 4, *v[1:]), (v[0], v[1] + 3, v[2]), (v[0], v[1], 3)])) for v in starts), key=lambda k: k.fun)
    print("Straightened by yaw, roll and shift", best.x.round(2), "gap", round(best.fun, 3))
    turn = Rotation.from_euler("x", -pitch, degrees=True) * Rotation.from_euler("yz", best.x[:2], degrees=True)
    for key in ("p", "n", "old_points"):
        store[key] = turn.apply(store[key]) + ((best.x[2], 0, 0) if key != "n" else 0)


def lid(points):
    """Triangles over scattered points, as seen along their thinnest direction."""
    flat = points - points.mean(0)
    axes = np.linalg.svd(flat, full_matrices=False)[2]
    return Delaunay(flat @ axes[:2].T).simplices


def smooth_parts(p, tri):
    """Number the surfaces that sharp edges separate."""
    corner, e = V.weld(p)[tri], p[tri]
    normal = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
    edges, face = np.sort(np.r_[corner[:, :2], corner[:, 1:], corner[:, [2, 0]]], 1), np.tile(np.arange(len(tri)), 3)
    order = np.lexsort(edges.T)
    edges, face = edges[order], face[order]
    _, first, count = np.unique(edges, axis=0, return_index=True, return_counts=True)
    a, b = face[first[count == 2]], face[first[count == 2] + 1]
    same = (normal[a] * normal[b]).sum(1) > .5
    return connected_components(coo_matrix((np.ones(same.sum()), (a[same], b[same])), (len(tri),) * 2), directed=False)[1]


def close(name, p, tri, n, u0, kind):
    """Take off the landing gear, ramp and stairs of a download and cover their openings."""
    spec, part = CLOSE[name], V.parts(p, tri)
    q = p * (-1, 1, -1)  # The nose at +z, as in CLOSE.
    within = lambda lo, hi: ((q >= lo) & (q <= hi)).all(1)[tri].all(1)
    for box in spec["boxes"]:
        inside = np.bincount(part, within(*box)) == np.bincount(part)
        inside[0] = False
        tri, kind, part = (k[~inside[part]] for k in (tri, kind, part))
    if "doors" in spec:
        surface = smooth_parts(p, tri)
        gone = np.zeros(surface.max() + 1, bool)
        for box in spec["doors"]:
            gone |= np.bincount(surface, within(*box)) == np.bincount(surface)
        tri, kind, part = (k[~gone[surface]] for k in (tri, kind, part))
    weld = V.weld(p)
    corner = weld[tri[part == 0]]
    edges, count = np.unique(np.sort(np.r_[corner[:, :2], corner[:, 1:], corner[:, [2, 0]]], 1), axis=0, return_counts=True)
    border = np.isin(weld, edges[count == 1])
    patches = []
    for lo, hi in spec["lids"]:
        points = np.unique(q[border & ((q >= lo) & (q <= hi)).all(1)].round(4), axis=0)
        assert len(points) > 3, (name, lo, hi)
        patches.append((points, lid(points)))
    rows = np.array([[(s * w, edge + (middle - edge) * (1 - s * s), z) for s in (-1, -.5, 0, .5, 1)] for z, w, edge, middle in spec["belly"]])
    quads = np.array([(r * 5 + c, r * 5 + c + 1, r * 5 + c + 6, r * 5 + c + 5) for r in range(len(rows) - 1) for c in range(4)])
    patches.append((rows.reshape(-1, 3), np.r_[quads[:, :3], quads[:, [0, 2, 3]]]))
    plain = np.median(u0[tri[part == 0]].reshape(-1, 2), 0)
    for points, faces in patches:
        t = points[faces] * (-1, 1, -1)
        normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        # Lids face down, or sideways over a door. The corners run the way of the download's own triangles.
        out = np.sign(normal[:, 1] * -1 if np.abs(normal[:, 1]).sum() > np.abs(normal[:, 0]).sum() else normal[:, 0] * t[:, 0, 0])
        t[out < 0] = t[out < 0][:, ::-1]
        normal = normal * out[:, None] / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
        start = len(p)
        p, n = np.r_[p, t.reshape(-1, 3)], np.r_[n, np.repeat(normal, 3, 0)]
        u0 = np.r_[u0, np.tile(plain, (len(t) * 3, 1))]
        tri, kind = np.r_[tri, start + np.arange(len(t) * 3).reshape(-1, 3)], np.r_[kind, np.full(len(t), -1)]
    own = p[tri]
    way = (np.cross(own[:, 1] - own[:, 0], own[:, 2] - own[:, 0]) * n[tri].mean(1)).sum(1)
    if np.median(way[:100]) < 0:
        added = kind < 0
        tri[added] = tri[added][:, ::-1]
    used, tri = np.unique(tri, return_inverse=True)
    return p[used], tri.reshape(-1, 3), n[used], u0[used], kind


def build(name):
    """Turn a download into a mesh file, borrowing the Apache's skeleton for the preview."""
    path, length, triangles, pitch = IMPORTS[name]
    target = V.CACHE / f"{name}_glb"
    run_blender("glb", V.ROOT / path, target, triangles, {None: "keep", "west": "west", "south": "south"}.get(pitch, "level"),
                *([CLOSE[name]["names"]] if "names" in CLOSE.get(name, {}) else []))
    store = dict(np.load(f"{target}.npz"))
    if "old_points" in store:
        straighten(store, pitch)
    data, old = V.read_mesh(V.SOURCES / "modern/apache.mesh")
    if name in CLOSE:
        store["p"], store["tri"], store["n"], store["u0"], store["kind"] = close(name, *(store[k] for k in ("p", "tri", "n", "u0", "kind")))
    p, n, tri = store["p"], store["n"], store["tri"]
    scale, middle = length / np.ptp(p[:, 2]), (p.min(0) + p.max(0)) / 2
    p = (p - middle) * scale
    if "old_points" in store:
        np.savez(V.CACHE / f"{name}_old.npz", points=(store["old_points"] - middle) * scale, colours=store["old_colours"])
    if "kind" in store:  # The material of each triangle in the download.
        np.savez(V.CACHE / f"{name}_old.npz", points=p[tri].mean(1), kind=store["kind"], names=store["names"])
    a = dict(p=p, n=n, u0=store["u0"], tri=tri)
    if "ta" in old:
        a["ta"] = np.tile([1., 0, 0, 1], (len(p), 1))
    if "ix" in old:
        a["ix"] = np.tile([0, -1, -1, -1], (len(p), 1))
        a["w"] = np.tile([1., 0, 0, 0], (len(p), 1))
    for key in ("u1", "u2", "u3"):
        if key in old:
            a[key] = store["u0"]
    a = {k: v.astype("<i4" if k in ("tri", "ix") else "<f4") for k, v in a.items()}
    V.write_mesh(V.CACHE / f"{name}_source.mesh", data, a, f"{name}_source.dds")
    subprocess.run(["magick", f"{target}.png", "-alpha", "off", "-define", "dds:mipmaps=0", str(V.CACHE / f"{name}_source.dds")], check=True)


def geometry(name):
    _, a = V.read_mesh(V.SOURCES / f"{V.VEHICLES[name]['mesh']}.mesh")
    p, tri = a["p"], a["tri"]
    e = p[tri]
    normal = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    if (normal * a["n"][tri].mean(1)).sum() < 0:
        normal = -normal
    return p, tri, normal, V.parts(p, tri)


def show_parts(name):
    p, tri, _, part = geometry(name)
    store = np.load(V.CACHE / f"{name}_raw.npz")
    used, base = store["used"], store["base"]
    pixel = part[store["face"][used]]
    amount = np.maximum(np.bincount(pixel, minlength=part.max() + 1), 1)
    mean = np.stack([np.bincount(pixel, base[used][:, c], part.max() + 1) / amount for c in range(3)], 1)
    lo, hi = p.min(0), p.max(0)
    print(name, "xyz", "  ".join(f"{a:.1f}..{b:.1f}" for a, b in zip(lo, hi)))
    for k in range(min(part.max() + 1, 60)):
        q = p[tri[part == k]].reshape(-1, 3)
        spans = "  ".join(f"{a:.1f}..{b:.1f}" for a, b in zip(q.min(0), q.max(0)))
        print(f"{k:3} tri {(part == k).sum():4}  xyz {spans}  old {mean[k].round().astype(int).tolist()}")


def classify(name, part, points, old, face):
    """Return a colour for every pixel that is not paint, and the weapons mask.

    The nose points to -z and y is up. Rules use the solid parts listed by the parts stage,
    a position, or the colour in the old texture where glass has no part of its own.
    """
    x, y, z = np.abs(points[:, 0]), points[:, 1], points[:, 2]
    r, _, b = old.T.astype(int)
    light = old.max(1).astype(int)
    tone = np.zeros((len(part), 3), np.float32)
    arms = np.zeros(len(part), bool)

    def put(mask, colour):
        tone[mask] = colour

    if name == "f16":
        arms = (x > 5) & (part >= 7) & ~np.isin(part, [29, 30, 31, 32])
        put((z > 10.2) & (x < 1.05) & (y > 1.2) & (y < 3.3), METAL)
        put((part > 0) & (x < 1.3) & (light < 60) & (z < 6), DARK)
        put((part == 0) & (b > r + 20) & (z < -3) & (y > 2.5), GLASS)
    elif name == "a10":
        put(np.isin(part, [13, 20]), DARK)
        put(np.isin(part, [2, 3]) & (light < 70), DARK)
        put(np.isin(part, [8, 9]) & (z > 6.7), METAL)
        put(part == 12, GLASS)
    elif name == "f15c":
        arms = part >= 3
        put((part == 0) & (z > 11.3) & (x > .3) & (x < 2.35) & (y < 3.4), METAL)
        put((part == 0) & (z > -9.8) & (z < -4.6) & (x < .95) & (y > 3.15) & (old.mean(1) < 128), GLASS)
    elif name == "b1":
        put(np.isin(part, [9, 10, 11, 12]), METAL)
        put(np.isin(part, [3, 4]) & (light < 80), DARK)
        put((part == 0) & (b > r + 14) & (z < -9), GLASS)
    elif name == "b52":
        put(np.isin(part, [10, 11, 12, 13]) & (light < 80), DARK)
        put((part >= 28) & (light < 125) & (x > 4), METAL)
        put((part == 0) & (z < -12.4) & (y > 1.7) & (light < 135), GLASS)
    elif name == "viking":
        # The download has no texture, so look up the colour of the nearest original triangle.
        store = np.load(V.CACHE / "viking_old.npz")
        near = store["colours"][cKDTree(store["points"]).query(points, workers=4)[1]]
        frame = store["colours"].max(1) < 130
        spots = store["points"][frame & (store["points"][:, 2] < -5.5) & (store["points"][:, 1] > -3.1)]
        # Only the window frames are coloured, so everything they enclose is glass.
        inside = Delaunay(spots[:, 2:0:-1]).find_simplex(np.c_[z, y]) >= 0
        put(inside & (y < -1.35), GLASS)
        put((near.max(1) < 130) & (z < -5.5) & (y > -3.1), DARK)
    elif name == "zvezda":
        store = np.load(V.CACHE / "zvezda_old.npz")
        kind = store["kind"][cKDTree(store["points"]).query(points, workers=4)[1]]
        put(kind == 1, GLASS)
        put((z > 10.45) & (x > .85) & (x < 4.05) & (y < 1) & np.isin(kind, [11, 12, 13]), METAL)
    elif name == "c17":
        put((part == 0) & (z < -13.1) & (y > -2.4) & (light < 45), GLASS)
        put(np.isin(part, [7, 8, 9, 10]) & (light < 50), DARK)
        put((np.isin(part, [12, 14]) & (z > -6.6) & (y < -2.1)) | (np.isin(part, [13, 15]) & (z > -4.6) & (y < -2.4)), METAL)
    elif name == "mig31":
        arms = np.isin(part, [10, 11, *range(18, 26)])
        put(part == 7, GLASS)
        put((part == 2) & (z > 13.6), METAL)
    elif name == "f111":
        store = np.load(V.CACHE / "f111_old.npz")
        glass = np.char.find(store["names"], "02 - Default") >= 0
        kind = store["kind"][face]
        put((kind >= 0) & glass[kind], GLASS)
        put(np.isin(part, [16, 17]) | ((z > 12) & (x > .3) & (x < 1.75) & (y < -.45) & (part == 0)), METAL)
    elif name == "apache":
        put((b > r + 6) & (b <= r + 25), ROTOR)
        put(b > r + 25, GLASS)
        put(np.isin(part, [13, 14, 26]), TYRE)
        put((part == 12) & (r > 100), DARK)
        put(np.isin(part, range(15, 23)), METAL)
    elif name == "chinook":
        put(np.isin(part, [1, 2, 5, 9]), ROTOR)
        put(np.isin(part, [3, 4]), METAL)
        put(np.isin(part, [6, 7, 8]), TYRE)
        put((part == 0) & (b > r + 14), GLASS)
    return tone, arms


def stamp(colour, points, normal, mark):
    """Paint a yellow disc with a black trefoil where the outer side surface passes the spot."""
    height, along, radius, inner = (*mark, 0)[:4]
    side = np.abs(normal[:, 0]) > .7 * np.maximum(np.linalg.norm(normal, axis=1), 1e-6)
    side |= np.abs(points[:, 0]) < .35  # Small fittings on a central tail fin.
    outer = (normal[:, 0] * points[:, 0] > 0) | (np.abs(points[:, 0]) < .3)
    dy, dz = (points[:, 1] - height) / radius, (points[:, 2] - along) / radius
    far, angle = np.hypot(dy, dz), np.degrees(np.arctan2(dz, -dy))
    disc = side & outer & (far < 1) & (np.abs(points[:, 0]) >= inner)
    blade = (np.abs((angle + 60) % 120 - 60) < 30) & (far > .26) & (far < .78)
    colour[disc] = YELLOW
    colour[disc & (blade | (far < .16) | (far > .9))] = BLACK


def prepare(name):
    """Bake shading, then keep what the liveries need for each pixel."""
    done = V.bake(name)
    store = dict(np.load(V.CACHE / f"{name}_bake.npz"))
    np.savez(V.CACHE / f"{name}_raw.npz", **store)
    return done


# Preview palettes are separate from installed livery keys.
PALETTES = {
    "light_grey": LIVERIES["normal"],
    "party": dict(top=V.SCHEMES["party"][0], belly=V.SCHEMES["party"][0], land_pattern=True,
                  patches=V.SCHEMES["party"][1]["patches"], nose=LIVERIES["normal"]["nose"], arms=LIVERIES["normal"]["arms"]),
    "flanker": dict(top=(74, 117, 134), belly=(74, 117, 134), frequency=4.15, full_blue=True,
                    nose=(185, 188, 190), arms=(179, 186, 192),
                    patches=[((67, 95, 113), .32, 17), ((134, 173, 184), .29, 36), ((88, 140, 157), .22, 55)]),
    "soviet": dict(top=(120, 125, 77), belly=(169, 174, 177), frequency=3.15, wrap_belly=True, nose=LIVERIES["normal"]["nose"], arms=(210, 216, 215),
                   patches=[((77, 87, 53), .36, 17), ((157, 143, 97), .25, 36), ((107, 84, 59), .15, 55)]),
}


def paint(name, liveries=None):
    store = dict(np.load(V.CACHE / f"{name}_raw.npz"))
    p, tri, flat, part = geometry(name)
    _, a = V.read_mesh(V.SOURCES / f"{V.VEHICLES[name]['mesh']}.mesh")
    face = store["face"]
    shape = face.shape
    face, points = face.ravel(), store["points"].reshape(-1, 3).astype(np.float32)
    tone, arms = classify(name, part[face], points, store["base"].reshape(-1, 3), face)
    bare = tone.any(1)
    if AIRCRAFT[name].get("camo"):
        base = np.where(bare[:, None], tone, store["base"].reshape(-1, 3))
        store.update(base=base.reshape(*shape, 3).astype(np.uint8), painted=~bare.reshape(shape))
        np.savez(V.CACHE / f"{name}_bake.npz", **store)
        V.paint(name, list(V.SCHEMES))
        return name
    # Smooth normals decide what is the underside, so round hulls get a clean edge.
    corner = p[tri[face]]
    e1, e2, d = corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0], points - corner[:, 0]
    d11, d12, d22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
    q1, q2 = (d * e1).sum(1), (d * e2).sum(1)
    det = np.maximum(d11 * d22 - d12 * d12, 1e-12)
    w1, w2 = ((d22 * q1 - d12 * q2) / det).clip(0, 1), ((d11 * q2 - d12 * q1) / det).clip(0, 1)
    n = a["n"][tri[face]]
    normal = n[:, 0] * (1 - w1 - w2)[:, None] + n[:, 1] * w1[:, None] + n[:, 2] * w2[:, None]
    up = normal[:, 1] / np.maximum(np.linalg.norm(normal, axis=1), 1e-6)
    top = np.clip((up + .3) / .1 + .5, 0, 1)[:, None]
    length = np.ptp(p[:, 2])
    x, z = np.abs(points[:, 0]), points[:, 2]
    # Panel joints: rings around the hull, and chordwise lines on the wings.
    step, width = length * PANEL_SPACING, length * PANEL_WIDTH
    wing = np.abs(flat[face][:, 1]) > .8
    joint = np.where(wing & (x > length * .07), np.abs((x + step / 2) % step - step / 2), np.abs((z + step / 2) % step - step / 2)) < width
    joint &= ~bare & ~arms
    nose = (z < {"f16": -9.6, "f15c": -12, "b1": -12.3, "b52": -14, "zvezda": -13.3, "c17": -14.1, "mig31": -9.9, "f111": -10, **({"a10": -11.2, "viking": -10.8} if liveries else {})}.get(name, -99)) & ~bare
    shade = store["shade"].ravel()
    if name == "viking":
        # Its lettering and roundel are cut into the mesh, so drop the outlines around them.
        old = np.load(V.CACHE / "viking_old.npz")
        colours, spots = old["colours"], old["points"]
        body = np.abs(colours - (224, 229, 231)).max(1) < 8
        cockpit = (spots[:, 2] < -5.5) & (spots[:, 1] > -3.1)
        engine = np.abs(colours - (165, 170, 173)).max(1) < 8
        marked = cKDTree(spots[~body & ~cockpit & ~engine]).query(points, distance_upper_bound=.5, workers=4)[0] < .5
        marked |= (points[:, 2] > 6) & (points[:, 1] > -.9)  # The tail fin.
        shade = np.where(marked, shade / store["line"].ravel(), shade)
    shade = shade * np.where(joint, .8, 1)
    wear = 1 + .035 * np.clip(V.field(points, zlib.crc32(name.encode()) % 997, length / 6) / 6, -1, 1)
    land_colours = None
    for key, livery in (liveries or LIVERIES).items():
        upper = np.array(livery["top"], np.float32)
        if livery.get("land_pattern"):
            # Sample the entire painted surface once for both conventional and nuclear variants.
            if land_colours is None:
                visible = store["used"].ravel() & ~bare & ~arms & ~nose
                sample = points - points[visible].min(0)
                scale = np.ptp(points[visible], axis=0).max() / V.PATCHES_PER_LENGTH
                shift = zlib.crc32(name.encode()) % 997
                land_colours = np.tile(upper, (len(points), 1))
                for rgb, share, seed in livery["patches"]:
                    field = V.field(sample, seed + shift, scale)
                    cut = np.quantile(field[visible], 1 - share)
                    land_colours += (rgb - land_colours) * np.clip((field - cut) / .35 + .5, 0, 1)[:, None]
            upper = land_colours
        elif livery.get("patches"):
            upper = np.tile(upper, (len(points), 1))
            visible = (top[:, 0] > .5) & ~bare & ~arms & store["used"].ravel()
            for rgb, share, seed in livery["patches"]:
                field = V.field(points, seed, length / livery.get("frequency", 2.45))
                cut = np.quantile(field[visible], 1 - share)
                upper += (rgb - upper) * np.clip((field - cut) / .6 + .5, 0, 1)[:, None]
        mask = np.ones_like(top) if livery.get("full_blue") or livery.get("land_pattern") else top
        if livery.get("wrap_belly"):
            # Vertical intake walls and ventral fins also sit below the paint line.
            y = points[:, 1]
            lower = up < -.13
            if name == "f16":
                lower |= ((x < 1.65) & (y < 2.03)) | (y < 1.53) | np.isin(part[face], [29, 30, 31, 32])
            elif name == "b1":
                lower |= np.isin(part[face], [3, 4, 13, 14, 15]) | ((x < 2.9) & (y < 1.49))
            elif name == "a10":
                lower |= (y < 1.53) | ((part[face] >= 14) & (part[face] <= 31))
            elif name == "viking":
                lower |= (y < -2.52) | ((x > 3.6) & (x < 6.2) & (y < -1.65) & (z < 1))
            elif name == "f15c":
                lower |= y < 2.15
            elif name == "b52":
                lower |= (part[face] >= 6) | (y < 1.42)
            elif name == "c17":
                lower |= np.isin(part[face], [7, 8, 9, 10, 12, 13, 14, 15]) | (y < -3.1)
            elif name == "mig31":
                lower |= (y < -2) | np.isin(part[face], [12, 13])
                lower &= ~np.isin(part[face], [5, 6])  # The fins lean outward.
            elif name == "f111":
                lower |= y < -1.75
            mask = (~lower)[:, None].astype(np.float32)
        colour = upper * mask + np.array(livery["belly"], np.float32) * (1 - mask)
        colour *= wear[:, None]
        if livery.get("full_blue"):
            y = points[:, 1]
            engines = {
                "a10": lambda: np.isin(part[face], [2, 3, 8, 9]),
                "b1": lambda: np.isin(part[face], [3, 4]),
                "b52": lambda: np.isin(part[face], range(6, 14)),
                "viking": lambda: (x > 3.6) & (x < 6.2) & (y < -1.65) & (z < 1),
                "c17": lambda: np.isin(part[face], [7, 8, 9, 10, 12, 13, 14, 15]),
                "mig31": lambda: (part[face] == 2) & (z > 10.5),
                "f111": lambda: np.isin(part[face], [16, 17]) | ((z > 10.4) & (x < 1.75) & (y < -.4)),
                "zvezda": lambda: (z > 9.6) & (x > .85) & (x < 4.05) & (y < 1),
                "f15c": lambda: (x < 2.45) & (y < 2.15) & (z > -4.5),
                "f16": lambda: ((z > 8.6) & (x < 1.15) & (y < 3.2)) | ((z > -4.4) & (z < 1.7) & (x < 1.26) & (y < 1.72)),
            }
            colour[engines[name]()] = livery["nose"]
        colour[nose] = livery["nose"]
        colour[arms] = livery["arms"]
        colour[bare] = tone[bare]
        if key == "nuclear" or livery.get("marked"):
            stamp(colour, points, normal, MARKS[name])
        image = (colour * shade[:, None]).reshape(*shape, 3)
        Image.fromarray(image.clip(0, 255).round().astype(np.uint8)).save(V.CACHE / f"{name}_{key}.png", compress_level=1)
    return name


def schemes(name):
    if AIRCRAFT[name].get("camo"):
        return {k: k.upper() for k in V.SCHEMES}
    return {k: v["label"] for k, v in LIVERIES.items()}


def render(names, only=None):
    for group in ([n for n in names if AIRCRAFT[n].get("camo")], [n for n in names if not AIRCRAFT[n].get("camo")]):
        if group:
            jobs = {n: dict(mesh=str(V.CACHE / f"{n}.mesh"), view=SIDE, idle=None, below=not AIRCRAFT[n].get("camo")) for n in group}
            V.blender("render", jobs, schemes=only or list(schemes(group[0])))


def icon(name, key):
    """The icon without a numeral, set to the middle of the space below the title."""
    image = V.icon(name, key)[None]
    rows = np.nonzero((np.asarray(image)[..., 3] > 200).any(1))[0]
    top = max(2, ICON_CENTRE - (rows[-1] - rows[0]) // 2)
    raised = Image.new("RGBA", image.size)
    raised.paste(image, (0, int(top - rows[0])))
    return raised


def numbered(name, key):
    """The icon with a sample tier numeral, and the same at one and a half times the size."""
    small = icon(name, key)
    numeral = Image.open(V.ROOT / V.TECH / "mechanized_equipment_1.dds").convert("RGBA").crop((119, 34, 144, 56))
    small.alpha_composite(numeral, (small.width - 25, 0))
    return small, small.resize((small.width * 3 // 2, small.height * 3 // 2), Image.LANCZOS)


def helicopter_sheet(names):
    cell, row = 480, 420
    image = Image.new("RGB", (cell * len(V.SCHEMES), 34 + row * len(names)), (102, 102, 68))
    draw = ImageDraw.Draw(image)
    for c, key in enumerate(V.SCHEMES):
        draw.text((c * cell + 12, 8), key.upper(), fill="white", font_size=18)
        for r, name in enumerate(names):
            x, y = c * cell, 34 + r * row
            image.paste(Image.open(V.CACHE / f"{name}_{key}_view.png").convert("RGB"), (x, y))
            small, big = numbered(name, key)
            image.paste(small, (x + 20, y + 370 - small.height // 2), small)
            image.paste(big, (x + 205, y + 370 - big.height // 2), big)
            draw.text((x + 10, y + 8), AIRCRAFT[name]["label"] if not c else "", fill=(20, 24, 30), font_size=18)
    image.save(OUTPUT / "proposal_helicopters.png")


def plane_sheet(names, key):
    """One row per role: from above, from below, from the side, and the icon."""
    cell, row = 480, 330
    image = Image.new("RGB", (cell * 3 + 290, 34 + row * len(names)), (102, 102, 68))
    draw = ImageDraw.Draw(image)
    draw.text((12, 8), LIVERIES[key]["label"], fill="white", font_size=18)
    for r, name in enumerate(names):
        y = 34 + r * row
        draw.rectangle((0, y, cell * 3, y + 319), fill=(204, 210, 223))
        for c, view in enumerate(("view", "below")):
            image.paste(Image.open(V.CACHE / f"{name}_{key}_{view}.png").convert("RGB"), (c * cell, y))
        side = Image.open(V.CACHE / f"{name}_{ICON_LIVERY[key]}_icon.png").convert("RGBA").resize((457, 320), Image.LANCZOS)
        image.paste(side, (cell * 2 + 11, y), side)
        small, big = numbered(name, ICON_LIVERY[key])
        image.paste(small, (cell * 3 + 20, y + 90 - small.height // 2), small)
        image.paste(big, (cell * 3 + 20, y + 190 - big.height // 2), big)
        draw.text((10, y + 8), AIRCRAFT[name]["label"], fill=(20, 24, 30), font_size=18)
    image.save(OUTPUT / f"proposal_planes_{key}.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stages", nargs="+", choices=["all", "prepare", "parts", "paint", "render", "sheet", "blimp"])
    parser.add_argument("--only", nargs="+", choices=list(AIRCRAFT), default=list(AIRCRAFT))
    parser.add_argument("--schemes", nargs="+", choices=list(V.SCHEMES), help="only paint and render helicopters in these colours, from the last prepare")
    args = parser.parse_args()
    if args.schemes:
        args.only = [n for n in args.only if AIRCRAFT[n].get("camo")]
        for name in args.only:
            V.paint(name, args.schemes)
        render(args.only, args.schemes)
        return
    stages = {"prepare", "paint", "render", "sheet"} if "all" in args.stages else set(args.stages)
    V.CACHE.mkdir(parents=True, exist_ok=True)
    if "prepare" in stages:
        for name in args.only:
            if name in IMPORTS:
                build(name)
        for name in args.only:
            V.split(name)
        V.blender("unwrap", args.only)
        with ProcessPoolExecutor(V.WORKERS) as pool:
            for line in pool.map(prepare, args.only):
                print(line, flush=True)
    if "parts" in stages:
        for name in args.only:
            show_parts(name)
    if "paint" in stages:
        with ProcessPoolExecutor(min(V.WORKERS, 4)) as pool:
            list(pool.map(paint, args.only))
    if "render" in stages:
        render(args.only)
    if "sheet" in stages:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        planes = [n for n in args.only if not AIRCRAFT[n].get("camo")]
        for key in ICON_LIVERY if planes else []:
            plane_sheet(planes, key)
        if len(planes) < len(args.only):
            helicopter_sheet([n for n in args.only if n not in planes])
    if "blimp" in args.stages:
        run_blender("blimp", V.UNITS / "armored_blimp_carrier/lok_armored_blimp_carrier.mesh", V.CACHE / "blimp_plain_icon.png")
        OUTPUT.mkdir(parents=True, exist_ok=True)
        V.icon("blimp", "plain")[None].save(OUTPUT / "blimp_icon.png")


if __name__ == "__main__":
    main()
