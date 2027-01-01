"""Finish the species infantry: Procione, Loutrien, Solakatzen (Nekaston), Axolin, Vasmar and Nekeox.

    python agent_tools/species_infantry.py build    repair the fitted soldiers, rig the giants, write their clips
    python agent_tools/species_infantry.py check    test the installed files, writes nothing

Fitted soldiers wear the human body, so they need the human skeleton, normal map and gloss.
The giants (Vasmar trees, Nekeox golems) have 12 bones of their own. Their unrigged shapes are in
model_sources/species_infantry. Weights and clips are made here, with limbs of fixed length, because
.anim files only store one size for each bone and cannot stretch a limb.
"""
import re
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
UNITS = ROOT / "gfx/models/units"
SOURCES = ROOT / "agent_tools/model_sources/species_infantry"
FITTED = ("procione", "loutrien", "solakatzen", "axolin", "kapybara", "platypus", "mole", "macaquian", "yinjite")
GIANTS = ("nekeox", "vasmar")
FPS = 30
FLAT = "fleet_normal.dds"  # Blue is 0. The shader reads blue as glow, so lok_flat_normal.dds lights soldiers at night.
BONES = ["root", "torso", "head", "upper-1", "fore-1", "Right_Hand_node", "upper1", "fore1", "leg-1", "shin-1", "leg1", "shin1"]
PARENT = [-1, 0, 1, 1, 3, 4, 1, 6, 0, 8, 0, 10]

# Joints of the right side (-x) and centre, the middle of the hand, the size of the gun and where it sits in the hand.
RIG = {
    "nekeox": dict(torso=(0, 3.1, 0), head=(0, 7.6, -1.2), shoulder=(2.35, 7.1, .2), elbow=(3.35, 5.45, 0), hand=(3.65, 3.1, 0),
                   hip=(1.2, 3.2, 0), knee=(1.4, 1.75, 0), gun=1.45, grip=(0, .55, -.35), smooth=14),
    "vasmar": dict(torso=(0, 3.2, 0), head=(0, 6.4, 0), shoulder=(1.4, 6.1, 0), elbow=(3.0, 6.1, 0), hand=(4.5, 4.85, 0),
                   hip=(1.0, 3.3, -.4), knee=(1.35, 2.0, -.75), gun=1.15, grip=(0, .05, -.1), smooth=5),
}


# --- Files ------------------------------------------------------------------------------

def read(data):
    """A mesh or clip as nested [name, {property: values}, [children]]."""
    assert data[:4] == b"@@b@"
    at, root = 4, ["", {}, []]
    stack = [root]
    while at < len(data):
        if data[at] == ord("["):
            depth = 0
            while data[at] == ord("["):
                depth, at = depth + 1, at + 1
            end = data.index(b"\0", at)
            node = [data[at:end].decode(), {}, []]
            at = end + 1
            del stack[depth:]
            stack[-1][2].append(node)
            stack.append(node)
            continue
        size = data[at + 1]
        name, kind = data[at + 2:at + 2 + size].decode(), chr(data[at + 2 + size])
        count, = struct.unpack_from("<I", data, at + 3 + size)
        at += 7 + size
        if kind == "s":
            values = []
            for _ in range(count):
                length, = struct.unpack_from("<I", data, at)
                values.append(data[at + 4:at + 4 + length].rstrip(b"\0").decode("latin1"))
                at += 4 + length
        else:
            values = np.frombuffer(data, "<i4" if kind == "i" else "<f4", count, at)
            at += 4 * count
        stack[-1][1][name] = values
    return root


def write(node, depth=0):
    out = [b"@@b@"] if not depth else [b"[" * depth + node[0].encode() + b"\0"]
    for name, values in node[1].items():
        head = b"!" + bytes([len(name)]) + name.encode()
        if isinstance(values, list):
            out.append(head + b"s" + struct.pack("<I", len(values)))
            out += [struct.pack("<I", len(v) + 1) + v.encode("latin1") + b"\0" for v in values]
        else:
            values = np.asarray(values)
            whole = values.dtype.kind == "i"
            out.append(head + (b"i" if whole else b"f") + struct.pack("<I", values.size) + values.astype("<i4" if whole else "<f4").tobytes())
    return b"".join(out + [write(child, depth + 1) for child in node[2]])


def sub(node, name):
    return [child for child in node[2] if child[0] == name]


def surfaces(root):
    """(shape, mesh) of each visible surface."""
    for shape in sub(root, "object")[0][2]:
        for mesh in sub(shape, "mesh"):
            if sub(mesh, "material")[0][1]["shader"] != ["Collision"]:
                yield shape, mesh


def skeleton(shape):
    return {bone[0]: bone for bone in sub(shape, "skeleton")[0][2]}


def weld(mesh):
    """Merge equal corners. The export gave every triangle its own three."""
    parts, skin = mesh[1], sub(mesh, "skin")[0][1]
    count = len(parts["p"]) // 3
    keys = [k for k in ("p", "n", "ta", "u0", "u1") if k in parts]
    columns = [np.round(parts[k].reshape(count, -1), 3) for k in keys] + [skin["ix"].reshape(count, -1), np.round(skin["w"].reshape(count, -1), 3)]
    _, first, new = np.unique(np.hstack(columns), axis=0, return_index=True, return_inverse=True)
    order = np.argsort(first)  # Keep the file's order.
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    first, new = first[order], rank[new.ravel()]
    for k in keys:
        parts[k] = parts[k].reshape(count, -1)[first].ravel()
    for k in ("ix", "w"):
        skin[k] = skin[k].reshape(count, -1)[first].ravel()
    tri = new[parts["tri"].reshape(-1, 3)]
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    parts["tri"] = tri.ravel().astype("i4")


def coarse(mesh, step):
    """Fewer triangles for tiny round parts: corners that share a cell of this size become one."""
    parts, skin = mesh[1], sub(mesh, "skin")[0][1]
    cells = np.round(parts["p"].reshape(-1, 3) / step).astype(int)
    _, first, new = np.unique(cells, axis=0, return_index=True, return_inverse=True)
    tri = new.ravel()[parts["tri"].reshape(-1, 3)]
    tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
    tri = tri[np.unique(np.sort(tri, 1), axis=0, return_index=True)[1]]
    for k, width in (("p", 3), ("n", 3), ("ta", 4), ("u0", 2)):
        parts[k] = parts[k].reshape(-1, width)[first].ravel()
    for k in ("ix", "w"):
        skin[k] = skin[k].reshape(-1, 4)[first].ravel()
    parts["tri"] = tri.ravel().astype("i4")


# --- Fitted soldiers --------------------------------------------------------------------

def maps(diffuse):
    """Normal and gloss map for a texture of the fitted soldiers, None keeps the gloss map."""
    if "generic_infantry_diffuse" in diffuse or re.fullmatch(r"lok_axolin_generic_grey\.dds", diffuse):
        return "lok_human_gear_infantry_normal.dds", "lok_human_gear_infantry_spec.dds"
    if "exoskeleton" in diffuse:
        return FLAT, "lok_exoskeleton_specular.dds"
    return FLAT, None


def fit(species):
    good = next(skeleton(shape) for shape, _ in surfaces(read((UNITS / "infantry_procione/lok_infantry_procione.mesh").read_bytes())))
    for path in sorted((UNITS / f"infantry_{species}").glob("*.mesh")):
        root = read(path.read_bytes())
        before = sum(len(mesh[1]["p"]) // 3 for _, mesh in surfaces(root))
        for shape in sub(root, "object")[0][2]:
            for name, bone in skeleton(shape).items():
                bone[1]["tx"] = good[name][1]["tx"]
        for _, mesh in surfaces(root):
            material = sub(mesh, "material")[0][1]
            normal, gloss = maps(material["diff"][0])
            material["n"], material["spec"] = [normal], [gloss] if gloss else material["spec"]
            weld(mesh)
            if material["diff"][0].startswith(("lok_loutrien_tiny", "lok_loutrien_material_003")) and len(mesh[1]["tri"]) > 1500:
                coarse(mesh, .025)
        path.write_bytes(write(root))
        print(path.name, before, "to", sum(len(mesh[1]["p"]) // 3 for _, mesh in surfaces(root)), "vertices,", sum(len(mesh[1]["tri"]) // 3 for _, mesh in surfaces(root)), "triangles")
    # The grey uniforms name their maps in the entity file.
    path = ROOT / f"gfx/entities/z_lok_infantry_{species}.gfx"
    text = path.read_bytes().decode()

    def settings(match):
        block = match[0]
        normal, gloss = maps(re.search(r'texture_diffuse = "([^"]+)"', block)[1])
        block = re.sub(r'(texture_normal = ")[^"]+', rf"\g<1>{normal}", block)
        return re.sub(r'(texture_specular = ")[^"]+', rf"\g<1>{gloss}", block) if gloss else block
    path.write_bytes(re.sub(r"meshsettings = \{[^}]*\}", settings, text).encode())


# --- Giants: weights --------------------------------------------------------------------

def joints(species):
    r = RIG[species]
    left, right = np.array([1, 1, 1.]), np.array([-1, 1, 1.])
    at = {"root": (0, 0, 0), "torso": r["torso"], "head": r["head"]}
    for side, way in (("-1", right), ("1", left)):
        at |= {"upper" + side: r["shoulder"] * way, "fore" + side: r["elbow"] * way, "leg" + side: r["hip"] * way, "shin" + side: r["knee"] * way}
    at["Right_Hand_node"] = r["hand"] * right
    return {name: np.array(at[name], float) for name in BONES}


def ramp(x, a, b):
    return np.clip((x - a) / (b - a), 0, 1)


def weights(species, p, old, trunk):
    """Share of each bone for each point. old is the bone each point hung on before, trunk is false for leaves."""
    w, side, x, y, z = np.zeros((len(p), 12)), p[:, 0] > 0, np.abs(p[:, 0]), p[:, 1], p[:, 2]
    if species == "nekeox":
        arm = np.isin(old, (3, 4, 6, 7))
        leg = np.isin(old, (8, 9, 10, 11))
        head = ~arm & (z < -1.15) & (x < .8) & (y > 6.3)
        fore, shin = ramp(y, 5.75, 5.15), ramp(y, 1.95, 1.5)
    else:
        arm = (x > 1.25) & (y > 4) & (y < 7.75)
        leg = np.isin(old, (8, 9, 10, 11)) & ~arm
        head = ~arm & (y > 6.35)
        fore, shin = ramp(x, 2.75, 3.3), ramp(y, 2.3, 1.5)
    w[~arm & ~leg & ~head, 1] = 1
    w[head, 2] = 1
    for s, upper, thigh in ((False, 3, 8), (True, 6, 10)):
        k = arm & (side == s)
        w[k, upper], w[k, upper + (1 if upper == 3 else 1)] = 1 - fore[k], fore[k]
        k = leg & (side == s)
        w[k, thigh], w[k, thigh + 1] = 1 - shin[k], shin[k]
    return w


def smooth(w, p, tri, rounds):
    """Let neighbours share weights, so a joint bends over some width instead of tearing."""
    spot = np.unique(p.round(3), axis=0, return_inverse=True)[1].ravel()
    t = spot[tri]
    edges = np.unique(np.sort(np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0)
    edges = edges[edges[:, 0] != edges[:, 1]]
    a, b = np.r_[edges[:, 0], edges[:, 1]], np.r_[edges[:, 1], edges[:, 0]]
    v, degree = np.zeros((spot.max() + 1, w.shape[1])), np.bincount(a, minlength=spot.max() + 1)[:, None]
    v[spot] = w
    for _ in range(rounds):
        total = np.zeros_like(v)
        np.add.at(total, a, v[b])
        v = .5 * v + .5 * total / np.maximum(degree, 1)
    return v[spot]


def islands(p, tri):
    """Number of the connected piece each point is on."""
    spot = np.unique(p.round(3), axis=0, return_inverse=True)[1].ravel()
    label = np.arange(spot.max() + 1)
    t = spot[tri]
    while True:
        low = label[t].min(1)
        new = label.copy()
        for k in range(3):
            np.minimum.at(new, t[:, k], low)
        new = new[new]
        if (new == label).all():
            return label[spot]
        label = new


def rig(species):
    root = read((SOURCES / f"lok_infantry_{species}.mesh").read_bytes())
    at = joints(species)
    for shape in sub(root, "object")[0][2]:
        frame = sub(shape, "skeleton")[0]
        assert [bone[0] for bone in frame[2]] == BONES
        for bone in frame[2]:
            bone[1]["tx"] = np.r_[np.eye(3).ravel(), -at[bone[0]]].astype("f4")
        for mesh in sub(shape, "mesh"):
            parts, skin, material = mesh[1], sub(mesh, "skin")[0][1], sub(mesh, "material")[0][1]
            leaves = "leaves" in material["diff"][0]
            p, tri = parts["p"].reshape(-1, 3).astype(float), parts["tri"].reshape(-1, 3)
            ix, share = skin["ix"].reshape(-1, 4), skin["w"].reshape(-1, 4)
            old = ix[np.arange(len(ix)), share.argmax(1)]
            if leaves or shape[0].endswith("_2"):  # Each leaf card and each eye moves as one piece.
                piece = islands(p, tri)
                number = np.unique(piece, return_inverse=True)[1].ravel()
                middle = np.stack([np.bincount(number, p[:, k]) / np.bincount(number) for k in range(3)], 1)
                w = weights(species, middle, np.full(len(middle), 2), False)
                if not leaves:
                    w = np.eye(12)[np.full(len(middle), 2)]
                w = np.eye(12)[w.argmax(1)][number]
            else:
                w = smooth(weights(species, p, old, True), p, tri, RIG[species]["smooth"])
            best = np.argsort(-w, 1)[:, :4]
            w = np.take_along_axis(w, best, 1)
            w[w < .02] = 0
            w /= w.sum(1, keepdims=True)
            skin["ix"], skin["w"] = np.where(w > 0, best, -1).astype("i4").ravel(), w.astype("f4").ravel()
            material["n"] = [FLAT]
            if leaves:
                material["shader"] = ["PdxMeshLokFoliage"]
            n, ta = parts["n"].reshape(-1, 3), parts["ta"].reshape(-1, 4).copy()
            bad = np.linalg.norm(np.cross(n, ta[:, :3]), axis=1) < .15
            if bad.any():
                axis = np.eye(3)[np.argmin(np.abs(n[bad]), 1)]
                flat = axis - n[bad] * (axis * n[bad]).sum(1, keepdims=True)
                ta[bad, :3] = flat / np.linalg.norm(flat, axis=1, keepdims=True)
                parts["ta"] = ta.ravel()
            weld(mesh)
    path = UNITS / f"infantry_{species}/lok_infantry_{species}.mesh"
    path.write_bytes(write(root))
    print(path.name, sum(len(mesh[1]["p"]) // 3 for _, mesh in surfaces(root)), "vertices")
    return root


# --- Giants: clips ----------------------------------------------------------------------

def turn(axis, degrees):
    a, (x, y, z) = np.radians(degrees), np.asarray(axis, float) / np.linalg.norm(axis)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k


X, Y, Z = np.eye(3)


def swing(a, b):
    """The shortest turn that brings direction a to b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    axis = np.cross(a, b)
    if np.linalg.norm(axis) < 1e-9:
        return np.eye(3)
    return turn(axis, np.degrees(np.arctan2(np.linalg.norm(axis), a @ b)))


def quaternion(m):
    k = np.array([[m[0, 0] - m[1, 1] - m[2, 2], 0, 0, 0], [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], 0, 0],
                  [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], 0],
                  [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], np.trace(m)]]) / 3
    return np.linalg.eigh(k)[1][:, -1]


def solve(at, pose, species):
    """Turn and place of each bone from a pose: turns of root, torso, head and legs, targets of the hands, aim of the gun."""
    m = {"root": pose.get("root", np.eye(3))}
    p = {"root": np.array(pose.get("shift", (0, 0, 0)), float)}

    def hang(bone, parent, own):
        m[bone], p[bone] = m[parent] @ own, p[parent] + m[parent] @ (at[bone] - at[parent])
    hang("torso", "root", pose.get("torso", np.eye(3)))
    hang("head", "torso", pose.get("head", np.eye(3)))
    for s in ("-1", "1"):
        hang("leg" + s, "root", turn(X, pose.get("leg" + s, 0)) @ turn(Z, float(s) * pose.get("spread", 0)))
        hang("shin" + s, "leg" + s, turn(X, pose.get("shin" + s, 0)))
        # Arm: elbow out and down, hand on its target. Targets are in the space of the root.
        way = np.array([float(s), 1, 1])
        rest_hand = np.array(RIG[species]["hand"]) * way
        shoulder = p["torso"] + m["torso"] @ (at["upper" + s] - at["torso"])
        upper, fore = at["fore" + s] - at["upper" + s], rest_hand - at["fore" + s]
        a, b = np.linalg.norm(upper), np.linalg.norm(fore)
        goal = p["root"] + m["root"] @ np.asarray(pose["hand" + s], float) - shoulder
        d = np.clip(np.linalg.norm(goal), abs(a - b) + .15, a + b - .03)
        ahead = goal / np.linalg.norm(goal)
        pole = m["root"] @ (np.asarray(pose.get("pole", (.9, -.6, .35))) * way)
        pole = pole - ahead * (pole @ ahead)
        pole /= np.linalg.norm(pole)
        c = (a * a + d * d - b * b) / (2 * a * d)
        elbow = shoulder + a * (c * ahead + np.sqrt(max(0, 1 - c * c)) * pole)
        m["upper" + s], p["upper" + s] = swing(m["torso"] @ upper, elbow - shoulder) @ m["torso"], shoulder
        m["fore" + s], p["fore" + s] = swing(m["upper" + s] @ fore, shoulder + d * ahead - elbow) @ m["upper" + s], elbow
        if s == "-1":
            z = -(m["root"] @ np.asarray(pose["aim"], float))
            z /= np.linalg.norm(z)
            x = np.cross(m["root"] @ np.asarray(pose.get("top", (0, 1, 0)), float), z)
            x /= np.linalg.norm(x)
            m["Right_Hand_node"] = np.stack([x, np.cross(z, x), z], 1)
            p["Right_Hand_node"] = shoulder + d * ahead + m["Right_Hand_node"] @ np.array(RIG[species]["grip"])
    return m, p


def wave(t, cycles=1, phase=0.):
    return np.sin(2 * np.pi * (cycles * t + phase))


def ease(t, a, b):
    s = np.clip((t - a) / (b - a), 0, 1)
    return s * s * (3 - 2 * s)


def kick(frame, shots):
    """Recoil: back within a frame, then forward again over six."""
    return sum(np.exp(-(frame - s) / 2.2) * (frame >= s) for s in shots)


def carry(species, sway=0.):
    """Gun held ready. The golem's fists are too big for two hands on one rifle."""
    if species == "nekeox":
        return {"hand-1": np.array([-2.9, 4.5 + sway, -2.2]), "hand1": np.array([3.6, 3.5 + sway, -.9]), "aim": np.array([.35, -.22, -1])}
    hand, aim = np.array([-1.75, 4.5 + sway, -2.0]), np.array([.9, .12, -.5])
    return {"hand-1": hand, "hand1": hand + aim / np.linalg.norm(aim) * 1.75 + (0, -.1, 0), "aim": aim}


def shoot(species, back):
    if species == "nekeox":
        return {"hand-1": np.array([-2.5, 5.7, -2.7 + .3 * back]), "hand1": np.array([2.9, 4.5, -1.9]), "aim": np.array([.03, .02 + .03 * back, -1])}
    hand, aim = np.array([-1.0, 5.05, -2.05 + .22 * back]), np.array([.1, .02 + .03 * back, -1])
    return {"hand-1": hand, "hand1": hand + aim / np.linalg.norm(aim) * 1.45 + (0, -.1, 0), "aim": aim}


def march(t, stride, lift):
    """Legs of one walking cycle: the knee bends only while the leg comes forward."""
    out = {}
    for s, phase in (("-1", 0.), ("1", .5)):
        # Forward is -z, so a positive turn about x brings the foot forward.
        out["leg" + s] = stride * wave(t, 1, phase) + lift * .45 * max(0, wave(t, 1, phase + .25))
        out["shin" + s] = -lift * max(0, wave(t, 1, phase + .25)) ** 1.5
    return out


def pose_at(clip, species, frame, count):
    t = frame / (count - 1)
    twist = .55 if species == "nekeox" else 1.
    if clip == "idle":
        pose = carry(species, .05 * wave(t, 2))
        pose |= {"torso": turn(Y, 2.5 * wave(t)) @ turn(X, .8 * wave(t, 2)), "head": turn(Y, 9 * twist * wave(t, 1, .1)), "spread": 2}
    elif clip == "move":
        pose = carry(species, .1 * wave(t, 2, .2)) | march(t, 21, 34)
        pose |= {"torso": turn(X, -4) @ turn(Y, -4 * wave(t)) @ turn(Z, 2.5 * wave(t)), "head": turn(Y, 3 * wave(t))}
    elif clip == "retreat":
        pose = carry(species, .16 * wave(t, 4, .2)) | march(2 * t, 27, 46)
        pose |= {"torso": turn(X, -11) @ turn(Y, -6 * wave(t, 2)) @ turn(Z, 3 * wave(t, 2)), "head": turn(X, 5)}
    elif clip == "attack":  # Standing shots.
        back = kick(frame, (14, 20, 26, 56, 62, 68))
        pose = shoot(species, back)
        pose |= {"torso": turn(Y, -14 * twist + .8 * wave(t)) @ turn(X, -3 + 1.6 * back), "head": turn(Y, 10 * twist), "leg-1": -10, "leg1": 12, "shin1": -10, "spread": 3}
    elif clip == "charge_mg_shoot":  # Advance while firing.
        back = kick(frame, (8, 14, 20, 38, 44, 50))
        pose = shoot(species, back) | march(t, 18, 32)
        pose |= {"torso": turn(X, -6 + 1.4 * back) @ turn(Y, -12 * twist - 3 * wave(t)), "head": turn(Y, 8 * twist)}
    elif clip == "training":  # Squats with the gun held out.
        down = (.5 - .5 * np.cos(2 * np.pi * 2 * t)) ** 1.2
        pose = carry(species)
        pose["hand-1"] = pose["hand-1"] + down * np.array([0, .9, -.5])
        pose["hand1"] = pose["hand1"] + down * np.array([0, .9, -.5])
        pose |= {"leg-1": 42 * down, "leg1": 42 * down, "shin-1": -72 * down, "shin1": -72 * down, "root": turn(X, -4 * down), "torso": turn(X, -10 * down), "head": turn(X, 8 * down), "spread": 7}
    else:  # Death: the knees give way, then it falls on its back.
        buckle, fall = ease(t, 0, .3), ease(t, .18, .62) ** 1.6
        pose = carry(species)
        out = np.array([3.9 if species == "nekeox" else 3.4, 4.2, .1])
        pose["hand-1"] = pose["hand-1"] * (1 - fall) + out * (-1, 1, 1) * fall
        pose["hand1"] = pose["hand1"] * (1 - fall) + out * fall
        pose["aim"] = pose["aim"] * (1 - fall) + np.array([-.5, -.8, -.2]) * fall
        pose |= {"leg-1": 24 * buckle, "leg1": 34 * buckle - 10 * fall, "shin-1": -42 * buckle + 20 * fall, "shin1": -58 * buckle + 40 * fall,
                 "root": turn(X, 86 * fall), "head": turn(X, 10 * buckle - 12 * fall), "spread": 5 * fall}
    return pose


CLIPS = {"idle": 180, "move": 41, "retreat": 51, "attack": 97, "charge_mg_shoot": 61, "training": 121, "death": 76}
# Beside a truck the giant stands further out, in every clip, or its feet go through the vehicle.
BESIDE = {"nekeox": (2.3, 0, -.5), "vasmar": (2.1, 0, -.3)}


def soles(root):
    """Points and weights of the solid parts, to stand the feet on the ground."""
    out = []
    for shape, mesh in surfaces(root):
        if "leaves" in sub(mesh, "material")[0][1]["diff"][0]:
            continue
        skin = sub(mesh, "skin")[0][1]
        ix, w = skin["ix"].reshape(-1, 4), skin["w"].reshape(-1, 4)
        full = np.zeros((len(ix), 12))
        for k in range(4):
            np.add.at(full, (np.arange(len(ix)), np.maximum(ix[:, k], 0)), w[:, k] * (ix[:, k] >= 0))
        out.append((mesh[1]["p"].reshape(-1, 3).astype(float), full))
    return np.vstack([a for a, _ in out]), np.vstack([b for _, b in out])


def clip_file(tracks, count, fps=FPS):
    """An .anim file. tracks: (bone, places, quaternions, size) in the space of the parent, one row for each frame."""
    info, samples = ["info", {"fps": np.array([fps], "f4"), "sa": np.array([count], "i4"), "j": np.array([len(tracks)], "i4")}, []], ["samples", {}, []]
    moving = {"t": [], "q": []}
    for bone, t, r, size in tracks:
        flags = ("t" if np.ptp(t, 0).max() > 1e-5 else "") + ("q" if np.ptp(r, 0).max() > 1e-6 else "")
        info[2].append([bone, {"sa": [flags], "t": t[0].astype("f4"), "q": r[0].astype("f4"), "s": np.array([size], "f4")}, []])
        for key, rows in (("t", t), ("q", r)):
            if key in flags:
                moving[key].append(rows)
    for key, rows in moving.items():
        if rows:
            samples[1][key] = np.stack(rows, 1).astype("f4").ravel()
    return write(["", {"pdxasset": np.array([1, 0], "i4")}, [info, samples]])


def clip(species, name, body, shift=(0, 0, 0)):
    at, count = joints(species), CLIPS[name]
    p, w = body
    places, turns, heights = [], [], []
    for frame in range(count):
        m, q = solve(at, pose_at(name, species, frame, count), species)
        low = sum(w[:, k] * ((p - at[b]) @ m[b][1] + q[b][1]) for k, b in enumerate(BONES)).min()
        heights.append(-low)
        places.append(q)
        turns.append(m)
    heights = np.array(heights)
    tracks = []
    for k, bone in enumerate(BONES):
        parent = BONES[PARENT[k]] if PARENT[k] >= 0 else None
        t, r = [], []
        for frame in range(count):
            m, q = turns[frame], places[frame]
            if parent:
                t.append(m[parent].T @ (q[bone] - q[parent]))
                r.append(quaternion(m[parent].T @ m[bone]))
            else:
                t.append(q[bone] + (0, heights[frame], 0) + np.asarray(shift))
                r.append(quaternion(m[bone]))
            # q and -q are the same turn, but the game blends between frames and clips, so keep one sign.
            if (r[-1] @ r[-2] if len(r) > 1 else r[-1][3]) < 0:
                r[-1] = -r[-1]
        tracks.append((bone, np.array(t), np.array(r), RIG[species]["gun"] if bone == "Right_Hand_node" else 1.))
    return clip_file(tracks, count)


def animate(species, root):
    folder, body = UNITS / f"infantry_{species}", soles(root)
    for old in folder.glob("*.anim"):
        old.unlink()
    lines = []
    for place, shift in (("", (0, 0, 0)), ("transport_", BESIDE[species])):
        for name in CLIPS:
            key = f"lok_infantry_{species}_{place}{name}"
            (folder / f"{key}.anim").write_bytes(clip(species, name, body, shift))
            lines.append(f'animation = {{ name = "{key}" file = "{key}.anim" }}\r\n')
    (folder / f"lok_infantry_{species}.asset").write_bytes("".join(lines).encode())
    meshes = ""
    for place in ("", "transport_"):
        rows = "".join(f'\t\tanimation = {{ id = "{n}" type = "lok_infantry_{species}_{place}{n}" }}\r\n' for n in CLIPS)
        meshes += f'\tpdxmesh = {{\r\n\t\tname = "lok_infantry_{species}_{place}mesh"\r\n\t\tfile = "gfx/models/units/infantry_{species}/lok_infantry_{species}.mesh"\r\n{rows}\t}}\r\n'
    (ROOT / f"gfx/entities/z_lok_infantry_{species}.gfx").write_bytes(f"objectTypes = {{\r\n{meshes}}}\r\n".encode())
    path = ROOT / f"gfx/entities/z_lok_infantry_{species}.asset"
    text = path.read_bytes().decode()
    text = re.sub(r'state = \{ name = "training"[^\r\n]*\}', 'state = { name = "training" animation = "training" animation_blend_time = 0.3 }', text)
    text = re.sub(r'state = \{ name = "death"[^\r\n]*\}', 'state = { name = "death" animation = "death" animation_blend_time = 0.3 looping = no }', text)
    path.write_bytes(text.encode())
    print(species, len(lines), "clips")


# --- Check ------------------------------------------------------------------------------

def check():
    faults = []
    human = next(skeleton(s) for s, _ in surfaces(read((UNITS / "infantry_human/lok_generic_infantry.mesh").read_bytes())))
    effects = set(re.findall(r"(?m)^Effect (\w+)", (ROOT / "gfx/FX/pdxmesh.shader").read_text("utf-8")))
    for species in FITTED + GIANTS + ("puffian", "kronk"):  # Independently built rigs.
        rig_bones = BONES
        for path in sorted((UNITS / f"infantry_{species}").glob("*.mesh")):
            for shape, mesh in surfaces(read(path.read_bytes())):
                name, bones, skin = f"{path.name} {shape[0]}", list(skeleton(shape).items()), sub(mesh, "skin")[0][1]
                material, ix, w = sub(mesh, "material")[0][1], skin["ix"].reshape(-1, 4), skin["w"].reshape(-1, 4)
                if species in ("puffian", "kronk"):
                    rig_bones = [bone for bone, _ in bones]
                if material["shader"][0] + "Skinned" not in effects:
                    faults.append(f"{name}: no effect {material['shader'][0]}Skinned")
                if material["n"] == ["lok_flat_normal.dds"]:
                    faults.append(f"{name}: lok_flat_normal.dds glows at night")
                if ((ix < 0) & (w > 0)).any() or ix.max() >= len(bones) or abs(w.sum(1) - 1).max() > .01:
                    faults.append(f"{name}: broken weights")
                if len(bones) > 50:
                    faults.append(f"{name}: over 50 bones")
                for k in np.unique(ix[w > 0]) if species in FITTED else ():
                    bone, data = bones[k]
                    if np.abs(data[1]["tx"] - human[bone][1]["tx"]).max() > .02:
                        faults.append(f"{name}: {bone} is not where the human soldier has it")
                n, ta = mesh[1]["n"].reshape(-1, 3), mesh[1]["ta"].reshape(-1, 4)
                if (np.linalg.norm(np.cross(n, ta[:, :3]), axis=1) < .15).sum() > 3:
                    faults.append(f"{name}: tangents along normals")
        gfx = (ROOT / f"gfx/entities/z_lok_infantry_{species}.gfx").read_text()
        if "lok_flat_normal" in gfx:
            faults.append(f"{species}: lok_flat_normal.dds in the entity file")
        for path in sorted((UNITS / f"infantry_{species}").glob("*.anim")):
            root = read(path.read_bytes())
            info, data = sub(root, "info")[0], sub(root, "samples")[0][1]
            if [b[0] for b in info[2]] != rig_bones:
                faults.append(f"{path.name}: wrong bones")
            q = data["q"].reshape(int(info[1]["sa"][0]), -1, 4)
            if ((q[1:] * q[:-1]).sum(2) < .9).any():
                faults.append(f"{path.name}: a limb jumps between frames")
            if "death" not in path.name and max(np.abs(data[k].reshape(len(q), -1)[0] - data[k].reshape(len(q), -1)[-1]).max() for k in data) > .02:
                faults.append(f"{path.name}: the loop does not close")
    print("\n".join(faults) or "species infantry: no faults")
    return not faults


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        for species in FITTED:
            fit(species)
        for species in GIANTS:
            animate(species, rig(species))
    elif sys.argv[1:] != ["check"]:
        raise SystemExit(__doc__)
    sys.exit(not check())
