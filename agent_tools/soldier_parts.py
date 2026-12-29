"""Build soldier meshes for infantry_camo.py: raised-heel Katzen legs, the pickelhaube and the goggles.

The pickelhaube comes from Hearts of Iron IV. The goggles are generated here.
Measurements are in mesh units: y up, front is -z.
"""
import struct

import numpy as np

import vehicle_camo as V

HEAD = 16  # Bone index of the head in every soldier mesh.
# Free areas of the textures as (left, top, right, bottom) shares. See infantry_camo.atlas().
CAP_UV = (.755, .008, .985, .228)
GOGGLE_UV = dict(rubber=(.295, .38, .375, .54), lens=(.395, .38, .475, .54))
HELMET = V.GAME / "integrated_dlc/dlc022_waking_the_tiger/gfx/models/units/GER_neutrality_infantry.mesh"


HELMET_TEXTURES = {"diff": "lok_katzen_helmet_diffuse.dds", "n": "lok_katzen_helmet_normal.dds", "spec": "lok_katzen_helmet_specular.dds"}


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def put(box, s):
    s = np.asarray(s, float)
    return np.c_[box[0] + s[:, 0] * (box[2] - box[0]), box[1] + s[:, 1] * (box[3] - box[1])]


def grid(points, uv, closed=False, out=None):
    """Triangles for a rows x columns sheet of points. out is a point the surface faces away from."""
    rows, cols = points.shape[:2]
    index = np.arange(rows * cols).reshape(rows, cols)
    a, b, c, d = index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]
    tri = np.r_[np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)]
    p = points.reshape(-1, 3)
    e = p[tri]
    area = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1)
    tri = tri[area > 1e-8]
    if out is not None:
        e = p[tri]
        normal = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
        if (normal * (e.mean(1) - out)).sum() < 0:
            tri = tri[:, ::-1]
    return p, uv.reshape(-1, 2), tri


def join(pieces):
    p, uv, n, tri, at = [], [], [], [], 0
    for q, t, f in pieces:
        same = V.weld(q)
        e = q[f]
        face = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
        total = np.zeros((same.max() + 1, 3))
        for k in range(3):
            np.add.at(total, same[f[:, k]], face)
        p.append(q), uv.append(t), n.append(unit(total)[same]), tri.append(f + at)
        at += len(q)
    return dict(p=np.vstack(p), u0=np.vstack(uv), n=np.vstack(n), tri=np.vstack(tri))


def finish(part, winding, rule):
    """Match the source mesh's winding, then add head skinning and tangents."""
    if winding < 0:
        part["tri"] = part["tri"][:, ::-1]
    count = len(part["p"])
    part["ix"] = np.tile([HEAD, -1, -1, -1], (count, 1))
    part["w"] = np.tile([1., 0, 0, 0], (count, 1))
    # With a neutral source, tangents() picks its own sign rule, so set the source soldier's rule afterwards.
    neutral = dict(uv=part["u0"][part["tri"]], ta=np.ones((count, 4)), tri=part["tri"])
    part["ta"] = V.tangents(part["p"], part["n"], part["u0"], part["tri"], neutral)
    signs = mirrored(part)
    corner = part["tri"][:, 0]
    if (part["ta"][corner, 3] * signs).sum() * rule < 0:
        part["ta"][:, 3] *= -1
    return part


def mirrored(a):
    """Sign of each triangle's texture direction, before the exporter's rule."""
    p, uv, tri = a["p"], a["u0"], a["tri"]
    e1, e2 = p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]
    d1, d2 = uv[tri[:, 1]] - uv[tri[:, 0]], uv[tri[:, 2]] - uv[tri[:, 0]]
    det = np.sign(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0])[:, None]
    t, b = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * det, (e2 * d1[:, :1] - e1 * d2[:, :1]) * det
    return np.sign((np.cross(a["n"][tri].mean(1), t) * b).sum(1))


def winding(a):
    e = a["p"][a["tri"]]
    return np.sign((np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]) * a["n"][a["tri"]].mean(1)).sum())


def append(a, part):
    shift = len(a["p"])
    out = {k: np.vstack([a[k], part[k]]) for k in ("p", "n", "ta", "u0", "ix", "w")}
    out["tri"] = np.vstack([a["tri"], part["tri"] + shift])
    return out


def keep(a, faces):
    used, tri = np.unique(a["tri"][faces], return_inverse=True)
    out = {k: v[used] for k, v in a.items() if k != "tri"}
    out["tri"] = tri.reshape(-1, 3)
    return out


def add_part(data, arrays, material):
    """Insert a second mesh with its own textures after the first one."""
    marks = list(V.tokens(data))
    first = next(i for i, t in enumerate(marks) if t[2] == "p")
    last = next(i for i, t in enumerate(marks) if t[2] == "w" and i > first)  # Copies the first part only.
    start, end = data.rindex(b"[[[mesh\0", 0, marks[first][0]), marks[last][1]
    out, at = bytearray(), start
    for begin, stop, name, kind, _, count in marks[first:last + 1]:
        body = None
        if name in arrays and kind in "if":  # The normal map name is also called n.
            flat = np.asarray(arrays[name]).ravel()
            body = struct.pack("<I", flat.size) + flat.astype("<f4" if kind == "f" else "<i4").tobytes()
        elif name in ("min", "max"):
            body = struct.pack("<I3f", 3, *getattr(arrays["p"], name)(0))
        elif name == "boundingsphere":
            middle = arrays["p"].mean(0)
            body = struct.pack("<I4f", 4, *middle, np.linalg.norm(arrays["p"] - middle, axis=1).max())
        elif name in material and kind == "s":
            text = material[name].encode() + b"\0"
            body = struct.pack("<II", 1, len(text)) + text
        if body is not None:
            out += data[at:begin] + b"!" + bytes([len(name)]) + name.encode() + kind.encode() + body
            at = stop
    return data[:end] + bytes(out) + data[at:end] + data[end:]


def rename_diffuse(data, name):
    """Point the uniform, which is the first mesh, at another diffuse texture."""
    begin, stop = next((t[0], t[1]) for t in V.tokens(data) if t[2] == "diff")
    text = name.encode() + b"\0"
    return data[:begin] + b"!\x04diffs" + struct.pack("<II", 1, len(text)) + text + data[stop:]


# --- Raised-heel legs -----------------------------------------------------------------

def leg(p, sole):
    """Lift one heel straight up into a hock, like the Loxian boot: flat sole in front, no tilt."""
    low = p[sole]
    middle = low[:, [0, 2]].mean(0)
    axis = np.linalg.svd(low[:, [0, 2]] - middle)[2][0]
    axis = axis * -np.sign(axis[1])  # Towards the toes, which point to -z.
    along = low[:, [0, 2]] @ axis
    toe, length, ground = along.max(), np.ptp(along), low[:, 1].min()
    raised, start, end, knee = .34, .72, .90, 1.5  # The sole stays flat up to `start` of its length.

    def move(q):
        behind = (toe - q[:, [0, 2]] @ axis) / length
        lift = np.clip((behind - start) / (end - start), 0, 1)
        fade = np.clip((knee - (q[:, 1] - ground)) / (knee - .15), 0, 1)
        up = raised * lift * lift * (3 - 2 * lift) * fade
        return q + up[:, None] * np.array([0, 1, 0])
    return move


def raise_heels(a):
    p, part = a["p"], V.parts(a["p"], a["tri"])
    legs = np.zeros(len(p), bool)
    legs[np.unique(a["tri"][part == 1])] = True
    out = {k: v.copy() for k, v in a.items()}
    for side in (-1, 1):
        chosen = legs & (np.sign(p[:, 0]) == side) & (p[:, 1] < 1.95)
        low = p[chosen][:, 1].min()
        move = leg(p, chosen & (p[:, 1] < low + .12))
        q = p[chosen].astype(float)
        # Bend normals and tangents by the local derivative of the move.
        step = 1e-3
        jacobian = np.stack([(move(q + step * e) - move(q - step * e)) / (2 * step) for e in np.eye(3)], -1)
        out["p"][chosen] = move(q)
        inverse = np.linalg.inv(jacobian + np.eye(3) * 1e-6)
        normal = unit(np.einsum("nji,nj->ni", inverse, a["n"][chosen]))
        tangent = np.einsum("nij,nj->ni", jacobian, a["ta"][chosen, :3])
        tangent -= normal * (tangent * normal).sum(1, keepdims=True)
        out["n"][chosen], out["ta"][chosen, :3] = normal, unit(tangent)
    return out


# --- Pickelhaube ----------------------------------------------------------------------

def helmet(way):
    """The base game's German pickelhaube, moved onto the longer Katzen skull. It keeps its own texture."""
    part = V.read_mesh(HELMET)[1]
    part["p"] = (part["p"] * [1.03, 1, 1.05] + [0, .02, .06]).astype("<f4")
    if winding(part) != way:
        part["tri"] = part["tri"][:, ::-1].copy()
    return part


# --- Goggles --------------------------------------------------------------------------

def goggles():
    """Wide goggles. The ski mask below them is painted by infantry_camo.cover_face()."""
    pieces = []
    phi = np.radians(np.linspace(-66, 66, 15))
    middle = np.array([0, 6.75, .02])
    bow = lambda y, grow: np.stack([(.345 + grow) * np.sin(phi), y - .02 * np.sin(phi) ** 2, .02 - (.50 + grow) * np.cos(phi)], -1)
    frame = lambda ys: np.stack([bow(y, g) for y, g in ys])
    side = np.linspace(0, 1, 15)
    for ys, name in ((((6.655, -.02), (6.66, .035), (6.695, .045)), "rubber"), (((6.695, .038), (6.76, .044), (6.835, .038)), "lens"),
                     (((6.835, .045), (6.87, .035), (6.875, -.02)), "rubber")):
        uv = np.vstack([np.c_[side, np.full(15, v)] for v in (.05, .5, .95)])
        pieces.append(grid(frame(ys), put(GOGGLE_UV[name], uv), out=middle))
    return join(pieces)


# --- Assembly -------------------------------------------------------------------------

def build(name, folder):
    """Write folder/name.mesh. Names are katzen, katzen_pickelhaube and generic."""
    if name == "generic":
        data, a = V.read_mesh(V.GAME / "gfx/models/units/western_european_infantry.mesh")
    else:
        data, a = V.read_mesh(V.SOURCES / "katzen/katzen_infantry.mesh")
    way, rule = winding(a), np.sign((mirrored(a) * a["ta"][a["tri"][:, 0], 3]).sum())
    extra = None
    if name == "generic":
        a = append(a, finish(goggles(), way, rule))
    else:
        part = V.parts(a["p"], a["tri"])
        cap = np.isclose(a["p"][a["tri"][part == 5]][..., 1].min(), 6.82, atol=.02)
        assert cap, "The field cap is no longer part 5"
        a = raise_heels(a)
        if name == "katzen":
            # The crown shares the trouser cloth, so give it its own place in the texture.
            crown = np.zeros(len(a["p"]), bool)
            crown[np.unique(a["tri"][part == 5])] = True
            crown &= a["u0"][:, 1] > .4
            t = a["u0"][crown]
            a["u0"][crown] = put(CAP_UV, (t - t.min(0)) / np.ptp(t, axis=0))
        else:
            # The ears stay upright and poke through the shell.
            # They share fur with the head, so each gets half of the corner that the cap would use.
            count = np.bincount(part)
            for k in np.nonzero(count == 174)[0]:
                own = np.unique(a["tri"][part == k])
                if a["p"][own][:, 1].min() < 6.8:
                    continue
                others = np.unique(a["tri"][part != k])
                assert not np.isin(own, others).any()
                left = a["p"][own][:, 0].mean() < 0
                u0, v0, u1, v1 = CAP_UV
                middle = (u0 + u1) / 2
                t = a["u0"][own]
                a["u0"][own] = put((u0, v0, middle - .004, v1) if left else (middle + .004, v0, u1, v1), (t - t.min(0)) / np.ptp(t, axis=0))
            a, extra = keep(a, part != 5), helmet(way)
    path = folder / f"{name}.mesh"
    types = {k: ("<i4" if k in ("tri", "ix") else "<f4") for k in a}
    a = {k: np.ascontiguousarray(v).astype(types[k]) for k, v in a.items()}
    diffuse = {"generic": "western_europe_infantry_diffuse.dds"}.get(name, f"{name}_infantry_diffuse.dds")
    kept = {t[2]: text_of(data, t) for t in V.tokens(data) if t[2] in ("n", "spec") and t[3] == "s"}
    V.write_mesh(path, data, a, diffuse)
    path.write_bytes(restore(path.read_bytes(), kept))
    if extra:
        path.write_bytes(add_part(path.read_bytes(), extra, HELMET_TEXTURES))
    return len(a["tri"]) + (len(extra["tri"]) if extra else 0)


def text_of(data, token):
    size, = struct.unpack_from("<I", data, token[4])
    return data[token[4] + 4:token[4] + 4 + size]


def restore(data, names):
    """vehicle_camo.write_mesh uses the flat vehicle normal and specular maps. Soldiers keep their own."""
    out, last = bytearray(), 0
    for start, end, name, kind, _, _ in V.tokens(data):
        if kind == "s" and name in names:
            text = names[name]
            out += data[last:start] + b"!" + bytes([len(name)]) + name.encode() + b"s" + struct.pack("<II", 1, len(text)) + text
            last = end
    return bytes(out + data[last:])
