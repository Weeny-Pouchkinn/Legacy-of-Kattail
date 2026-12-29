"""Fit the exoskeleton and the power armor to the game soldier's skeleton and render proposals.

    python agent_tools/power_armor.py extract fit paint render sheet   everything
    python agent_tools/power_armor.py render --only armor               only pictures whose name starts so

Sources, all CC BY 4.0: agent_tools/data/exoskeleton by CharzyXD and heavy_soldier by casci.soft. Everything is in Blender space: z up, front towards -y, left hand at +x.
Soldiers and camouflage come from infantry_camo.py, rifles from build_ground_units.py.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "agent_tools/cache/power_armor"
OUTPUT = ROOT / "agent_tools/output/power_armor"
DATA = ROOT / "agent_tools/data"
SOLDIERS = ROOT / "agent_tools/cache/infantry_camo"
RIFLES = ROOT / "agent_tools/cache/vehicle_camo"
UNITS = ROOT / "gfx/models/units"
SOURCES = ROOT / "agent_tools/model_sources"
FRAME = "vehicles/motorized_frame.mesh"
CLIPS = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV/gfx/models/units")
KINDS = ("exoskeleton", "heavy_soldier")
# Pieces to keep, with the triangles each may use.
PIECES = {
    "exoskeleton": {"anisotropic2": 7500, "anisotropic14": 100, "anisotropic12": 40, "blinn8": 60},  # The rest is the helmet.
    "heavy_soldier": {"ParteInferior": 2200, "Casco": 1300, "ParteSuperior": 3300},  # Without face and hair, hidden by the visor.
}
SIDES = (("L", "Left", 1), ("R", "Right", -1))
# Joints of the two unrigged models, left side, in metres. Read from the views and from the rings around the limbs.
JOINTS = {
    "exoskeleton": dict(hip=(.09, -.65, .95), knee=(.11, -.64, .62), ankle=(.14, -.58, .09), toe=(.145, -.78, .02),
                        shoulder=(.22, -.59, 1.47), elbow=(.33, -.60, 1.11), wrist=(.40, -.65, .84), finger=(.42, -.69, .70),
                        waist=(0, -.62, 1.12), neck=(0, -.60, 1.50), crown=(0, -.62, 1.8)),
    "heavy_soldier": dict(hip=(.12, .05, 1.0), knee=(.18, .02, .56), ankle=(.24, .08, .16), toe=(.27, -.10, .04),
                          shoulder=(.26, .07, 1.63), elbow=(.41, .06, 1.38), wrist=(.51, 0, 1.12), finger=(.53, -.03, .95),
                          waist=(0, .03, 1.15), neck=(0, .04, 1.78), crown=(0, 0, 2.1)),
}


# --- Blender: extract -------------------------------------------------------------------

def extract(kind):
    import bpy
    sys.path.insert(0, str(ROOT / "agent_tools"))
    from build_ground_units import simplify

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(DATA / kind / f"{kind}.glb"))
    scene = bpy.context.scene
    meshes = {}
    for piece in PIECES[kind]:
        obj = next(o for o in scene.objects if o.type == "MESH" and piece in o.name + (o.parent.name if o.parent else "") + o.data.materials[0].name)
        meshes[piece] = obj
    out = dict(p=[], tri=[], uv=[], piece=[])
    at = 0
    for k, (piece, obj) in enumerate(meshes.items()):
        data = bpy.data.meshes.new_from_object(obj)
        data.transform(obj.matrix_world)
        lean = bpy.data.objects.new("lean", data)
        scene.collection.objects.link(lean)
        thin(lean, PIECES[kind][piece], simplify)
        if kind == "exoskeleton":  # No usable texture coordinates of its own.
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.003)
            bpy.ops.object.mode_set(mode="OBJECT")
        data = lean.data
        data.calc_loop_triangles()
        layer = data.uv_layers.active.data
        points = [list(v.co) for v in data.vertices]
        out["p"] += points
        out["tri"] += [[at + i for i in t.vertices] for t in data.loop_triangles]
        out["uv"] += [[(layer[i].uv[0], 1 - layer[i].uv[1]) for i in t.loops] for t in data.loop_triangles]
        out["piece"] += [k] * len(data.loop_triangles)
        at += len(points)
    np.savez(CACHE / f"{kind}_raw.npz", **{k: np.array(v) for k, v in out.items()})
    print("DONE", kind, len(out["tri"]), "triangles")


def thin(obj, target, simplify, small=150):
    """Fewer triangles part by part. Small parts stay whole, since collapsing them smears their texture."""
    import bpy
    simplify(obj, 10 ** 9)  # Only joins the split corners.
    bpy.ops.mesh.separate(type="LOOSE")
    parts = list(bpy.context.selected_objects)
    count = {o: len(o.data.polygons) for o in parts}
    kept = sum(n for n in count.values() if n <= small)
    ratio = max(.05, (target - kept) / max(1, sum(count.values()) - kept))
    for part in parts:
        if count[part] > small and ratio < 1:
            simplify(part, max(60, int(count[part] * ratio)))
    bpy.ops.object.select_all(action="DESELECT")
    for part in parts:
        part.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.join()


def importer():
    """The mesh add-on with settings of its own. Parallel Blenders would garble the user's shared settings file."""
    import tempfile
    import types
    stub = types.ModuleType("appdirs")
    folder = tempfile.mkdtemp(prefix="lok_pdx_")
    stub.user_data_dir = lambda *_, **__: folder + "/settings"
    sys.modules["bl_ext.user_default.io_pdx_mesh.external.appdirs"] = stub
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as io
    return io


def skeleton(look="generic"):
    """Rest places of a soldier's bones. The Katzen rest pose differs from the others."""
    import bpy
    io = importer()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = LOOKS[look][0]
    io.import_meshfile(str(mesh if isinstance(mesh, Path) else SOLDIERS / mesh), join_materials=False)
    rig = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    bones = {b.name: [list(row) for row in rig.matrix_world @ b.matrix_local] for b in rig.data.bones}
    # Where the rifle runs through the left hand while the soldier stands, seen from the rest pose.
    io.import_animfile(str(CLIPS / IDLE))
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    gun = (rig.matrix_world @ rig.pose.bones["Right_Hand_node"].matrix).to_3x3()
    back = (rig.matrix_world @ rig.data.bones["LeftHand"].matrix_local).to_3x3() @ (rig.matrix_world @ rig.pose.bones["LeftHand"].matrix).to_3x3().inverted()
    bones["left_grip"] = [list(row) for row in back @ gun]
    (CACHE / f"skeleton_{look}.json").write_text(json.dumps(bones))
    print("DONE skeleton", look)


# --- Fit --------------------------------------------------------------------------------

def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def frame(axis, hint):
    axis = unit(np.asarray(axis, float))
    side = unit(np.asarray(hint, float) - axis * np.dot(hint, axis))
    return np.stack([side, axis, np.cross(side, axis)], 1)


class Segment:
    """Moves the stretch a-b of the source onto A-B of the soldier, thickened by `thick`."""

    def __init__(self, bone, a, b, hint, A, B, Hint, thick, radius=.08, rest=None):
        self.bone, self.a, self.b, self.radius = bone, np.array(a, float), np.array(b, float), radius
        self.A, self.B = np.array(A, float), np.array(B, float)
        length = np.linalg.norm(self.B - self.A) / np.linalg.norm(self.b - self.a) if rest is None else rest
        thick = np.broadcast_to(thick, 2)
        self.turn = frame(self.B - self.A, Hint) @ np.diag([thick[0], length, thick[1]]) @ frame(self.b - self.a, hint).T

    def move(self, p):
        return self.A + (p - self.a) @ self.turn.T

    def distance(self, p):
        d = self.b - self.a
        t = np.clip((p - self.a) @ d / (d @ d), 0, 1)[:, None]
        return np.linalg.norm(p - self.a - t * d, axis=1) / self.radius


def figure(kind, bones):
    """Segments of an unrigged model."""
    J = JOINTS[kind]
    at = lambda name: np.array(bones[name])[:3, 3]
    exo = kind == "exoskeleton"
    # Sideways and front-to-back growth: the frame has to clear the clothes, the armor replaces them.
    torso, arm, leg, head = ((4.7, 5.1), 5.0, 5.2, 4) if exo else ((3.35, 3.5), 3.5, 3.45, 3.6)
    x = (1, 0, 0)
    hip, waist, neck, crown = [np.array(J[k]) * ((0, 1, 1) if k == "hip" else 1) for k in ("hip", "waist", "neck", "crown")]
    Hip, Waist = np.array([0, .09, 3.456]), np.array([0, .07, 4.45])
    Neck = at("head") + [0, 0, -.1]
    if exo:  # The belt keeps its shape and sits on the soldier's belt.
        Hip = Waist - [0, 0, 5 * (waist - hip)[2]]
    out = [Segment("Hip", hip, waist, x, Hip, Waist, x, torso, .15), Segment("back_mid", waist, neck, x, Waist, Neck, x, torso, .19),
           Segment("head", neck, crown, x, Neck, Neck + [0, -.05, 1.15], x, head, .13)]
    for _, side, sign in SIDES:
        own = {k: np.array(v) * (sign, 1, 1) for k, v in J.items()}
        hand = at(f"{side}Hand") + (at(f"{side}_Hand_node") - at(f"{side}Hand")) * 1.1
        arms = [("Arm", "shoulder", "elbow", at(f"{side}Arm"), at(f"{side}ForeArm"), arm, .07),
                ("ForeArm", "elbow", "wrist", at(f"{side}ForeArm"), at(f"{side}Hand"), arm, .06), ("Hand", "wrist", "finger", at(f"{side}Hand"), hand, arm, .05)]
        legs = [("UpLeg", "hip", "knee", at(f"{side}UpLeg"), at(f"{side}Leg"), leg, .10), ("Leg", "knee", "ankle", at(f"{side}Leg"), at(f"{side}Foot"), leg, .08),
                ("Foot", "ankle", "toe", at(f"{side}Foot"), at(f"{side}ToeBase"), leg, .06)]
        for limb, hint in ((arms, None), (legs, x)):
            for bone, a, b, A, B, thick, radius in limb:
                if bone == "Foot":  # Flat on the ground, whatever the height of the ankles.
                    ground = lambda q: np.array(q) * (1, 1, 0)
                    out.append(Segment(side + bone, ground(own[a]), ground(own[b]), (0, 0, 1), ground(A), ground(B), (0, 0, 1), 4.2 if exo else thick, radius, rest=4.4 if exo else thick))
                    continue
                src = hint or np.cross(own[b] - own[a], (0, -1, 0))
                dst = hint or np.cross(B - A, (0, -1, 0))
                out.append(Segment(side + bone, own[a], own[b], src, A, B, dst, thick, radius))
    return out


HELMET = (1.27, 1.08, .93)


def regions(p, bones):
    """Bones of the exoskeleton's frame by place in the source, with short joints. Belt, back and shoulders stay stiff."""
    ramp = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)
    x, z = np.abs(p[:, 0]), p[:, 2]
    arm = np.maximum(ramp(x, .27, .31) * ramp(-z, -1.44, -1.39), ramp(x, .34, .36)) * ramp(z, .68, .70)
    leg = ramp(-z, -.95, -.92) * (1 - arm)
    body = 1 - arm - leg
    chest = ramp(z, 1.06, 1.16)
    fore, shin, foot = ramp(-z, -1.12, -1.08), ramp(-z, -.64, -.59), ramp(-z, -.11, -.06)
    parts = {"Hip": body * (1 - chest), "back_mid": body * chest, "Arm": arm * (1 - fore), "ForeArm": arm * fore,
             "UpLeg": leg * (1 - shin), "Leg": leg * shin * (1 - foot), "Foot": leg * shin * foot}
    out = np.zeros((len(p), len(bones)))
    for k, bone in enumerate(bones):
        name = bone.replace("Left", "").replace("Right", "")
        if name in parts:
            out[:, k] = parts[name] * (1 if name == bone else (p[:, 0] > 0) == bone.startswith("Left"))
    return out


def fit(kind):
    # The exoskeleton goes over each kind of soldier. The closed armors replace the generic one.
    for look in LOOKS if kind == "exoskeleton" else ["generic"]:
        fit_to(kind, look)


def fit_to(kind, look):
    sys.path.insert(0, str(ROOT / "agent_tools"))
    import vehicle_camo as V
    raw = np.load(CACHE / f"{kind}_raw.npz")
    bones = json.loads((CACHE / f"skeleton_{look}.json").read_text())
    p, tri = raw["p"].astype(float), raw["tri"]
    segments = figure(kind, bones)
    if kind == "exoskeleton":  # No mechanical hands: the soldier's own hold the rifle.
        solid = V.parts(p, tri)
        middle = np.array([(p[tri[solid == n]].reshape(-1, 3).min(0) + p[tri[solid == n]].reshape(-1, 3).max(0)) / 2 for n in range(solid.max() + 1)])
        stays = ~((np.abs(middle[:, 0]) > .36) & (middle[:, 2] < .81))[solid]
        tri, raw = tri[stays], dict(uv=raw["uv"][stays], piece=raw["piece"][stays])
    if kind == "exoskeleton":
        # Leftovers of the source: the end of the spine below the belt and the post behind the neck.
        q = p[tri].mean(1)
        frame_part = V.parts(p, tri) == V.parts(p, tri)[q[:, 2].argmax()]  # Not the thigh rings, which meet in the middle.
        stays = ~(frame_part & (np.abs(q[:, 0]) < .055) & ((q[:, 2] < .93) | (q[:, 2] > 1.5)))
        tri, raw = tri[stays], dict(uv=raw["uv"][stays], piece=raw["piece"][stays])
        weight = regions(p, [s.bone for s in segments])
    else:
        distance = np.stack([s.distance(p) for s in segments], 1)
        for k, s in enumerate(segments):  # An arm never pulls the other side.
            if s.bone.startswith(("Left", "Right")):
                distance[(p[:, 0] > 0) != s.bone.startswith("Left"), k] += 9
        weight = np.exp(-(distance - distance.min(1, keepdims=True)) * 7)
        weight[weight < .04] = 0
    weight = np.where(weight >= np.sort(weight, 1)[:, -4:-3], weight, 0) if weight.shape[1] > 4 else weight
    weight /= weight.sum(1, keepdims=True)
    moved = sum(weight[:, k:k + 1] * s.move(p) for k, s in enumerate(segments))
    if kind == "exoskeleton":
        # Rings, discs and pistons move as one solid and keep their round shape.
        solid = V.parts(p, tri)
        for n in range(solid.max() + 1):
            own = np.unique(tri[solid == n])
            low, high = p[own].min(0), p[own].max(0)
            middle = (low + high) / 2
            if (high - low)[2] > .35 or abs(middle[0]) < .06:
                continue
            if .2 < abs(middle[0]) < .3 and 1.08 < middle[2] < 1.3:
                middle_weight = np.array([float(s.bone == ("LeftArm" if middle[0] > 0 else "RightArm")) for s in segments])
            else:
                middle_weight = regions(middle[None], [s.bone for s in segments])[0]
            k = middle_weight.argmax()
            left, sizes, right = np.linalg.svd(segments[k].turn)
            axes = np.linalg.svd(p[own] - p[own].mean(0), full_matrices=False)[2]
            if (tri[solid == n].shape[0] == 96) and np.ptp(p[own], axis=0).max() > .08 and segments[k].bone.endswith("Arm"):
                # The source's cuffs hang beside its thin arms. Put them around the soldier's.
                along = (segments[k].B - segments[k].A) / np.linalg.norm(segments[k].B - segments[k].A)
                centre = segments[k].A + along * ((segments[k].move(middle) - segments[k].A) @ along)
                side = np.cross(along, (0, 1, 0))
                side /= np.linalg.norm(side)
                moved[own] = centre + (p[own] - p[own].mean(0)) @ axes.T @ np.stack([side, np.cross(along, side), along]) * 5
                weight[own] = np.eye(len(segments))[k]
                continue
            moved[own] = segments[k].move(middle) + (p[own] - middle) @ (left @ right * np.prod(sizes) ** (1 / 3)).T
            weight[own] = np.eye(len(segments))[k]
    if kind == "heavy_soldier":  # The source's helmet is narrow and tall.
        own = np.unique(tri[raw["piece"] == list(PIECES[kind]).index("Casco")])
        low, high = moved[own].min(0), moved[own].max(0)
        base = np.array([(low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2]])
        moved[own] = base + (moved[own] - base) * HELMET
    moved[:, 2] -= min(0, moved[:, 2].min())
    out = dict(p=moved, tri=tri, uv=raw["uv"], piece=raw["piece"], weight=weight, bones=np.array([s.bone for s in segments]))
    np.savez(CACHE / (f"{kind}_{look}.npz" if kind == "exoskeleton" else f"{kind}.npz"), **out)
    print("FITTED", kind, look, len(tri), "triangles, box", moved.min(0).round(2), moved.max(0).round(2))


# --- Paint ------------------------------------------------------------------------------

def image_of(kind, index, mode="RGB"):
    import io
    import struct
    from PIL import Image
    raw = (DATA / kind / f"{kind}.glb").read_bytes()
    size = struct.unpack("<I", raw[12:16])[0]
    doc, blob = json.loads(raw[20:20 + size]), raw[28 + size:]
    view = doc["bufferViews"][doc["images"][index]["bufferView"]]
    return Image.open(io.BytesIO(blob[view.get("byteOffset", 0):][:view["byteLength"]])).convert(mode)


def paint(kind):
    {"exoskeleton": paint_exoskeleton, "heavy_soldier": paint_armor}[kind]()
    print("PAINTED", kind)


SCHEMES = ("woodland", "desert", "tundra", "grey", "imperial")
STEEL, GUNMETAL = (132, 136, 141), (72, 77, 83)


def bake(p, tri, uv, seam, size=1024):
    """Rest position of every texture pixel and the vehicles' dark contour on hard edges."""
    import vehicle_camo as V
    from scipy.ndimage import distance_transform_edt
    points, used, line, face = np.zeros((size, size, 3), np.float32), np.zeros((size, size), bool), np.ones((size, size), np.float32), np.zeros((size, size), int)
    hard = V.hard_edges(p, tri)
    for index, q in enumerate(uv * size):
        lo, hi = np.floor(q.min(0) - 1).astype(int).clip(0), np.ceil(q.max(0) + 1).astype(int).clip(max=size)
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
        e1, e2 = q[1] - q[0], q[2] - q[0]
        det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-9 or not gx.size:
            continue
        w1 = ((gx - q[0, 0]) * e2[1] - (gy - q[0, 1]) * e2[0]) / det
        w2 = ((gy - q[0, 1]) * e1[0] - (gx - q[0, 0]) * e1[1]) / det
        inside = (w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1)
        rows, cols = np.nonzero(inside)
        bary = np.stack([1 - w1 - w2, w1, w2], -1)[inside]
        rows, cols, e = rows + lo[1], cols + lo[0], p[tri[index]]
        points[rows, cols], used[rows, cols], face[rows, cols] = bary @ e, True, index
        if hard[index].any() and len(rows):
            tall = np.linalg.norm(np.cross(e[1] - e[0], e[2] - e[0])) / np.maximum(np.linalg.norm(e[[2, 0, 1]] - e[[1, 2, 0]], axis=1), 1e-9)
            gap = (bary * tall)[:, hard[index]] / np.maximum(np.minimum(seam, tall[hard[index]] * .22), 1e-9)
            line[rows, cols] = np.where(gap.min(1) < 1, .5, 1)
    near = tuple(distance_transform_edt(~used, return_distances=False, return_indices=True))
    return points[near], used, line[near], face[near]


def camo(sample, inner, scheme, wavelength):
    import infantry_camo as C
    if scheme == "imperial":  # Plain, like the imperial jacket.
        return np.tile(np.array(C.IMPERIAL["tunic"], np.float32), (len(sample), 1))
    return C.camouflage(sample, inner, scheme, "generic", wavelength)


def muted(colour):
    """Plates: the same camouflage, darker and with less colour than the cloth."""
    grey = colour.mean(-1, keepdims=True)
    return (grey + (colour - grey) * .74) * .93


def specular(name, shine, metal, gloss):
    """The game's specular map: green is reflection, blue is metal and alpha is gloss."""
    from PIL import Image
    image = np.stack([np.zeros_like(shine), shine, metal, gloss], -1)
    Image.fromarray(image.clip(0, 255).astype(np.uint8), "RGBA").save(CACHE / f"{name}_specular.png")


def paint_exoskeleton():
    """Camouflaged plates and bare steel joints, both with brushed metal, worn edges and dark contours."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    import vehicle_camo as V
    for look in LOOKS:
        np.savez(CACHE / f"exoskeleton_{look}_ready.npz", **np.load(CACHE / f"exoskeleton_{look}.npz"))
    a = dict(np.load(CACHE / "exoskeleton_generic.npz"))
    points, used, line, face = bake(a["p"], a["tri"], a["uv"], .035)
    solid = V.parts(a["p"], a["tri"])
    # Rings, rods and hinges are bare. Everything on the large frame and the wide plates is painted.
    size = np.array([np.sort(np.ptp(a["p"][np.unique(a["tri"][solid == n])], axis=0)) for n in range(solid.max() + 1)])
    bare = ((size[:, 1] < .62) | (size[:, 0] < .10))[solid][face]
    rng = np.random.default_rng(4)
    noise = rng.normal(size=line.shape)
    brushed = gaussian_filter(noise, (.6, 14)) / .13 * .035 + gaussian_filter(noise, 22) / .013 * .05
    scratch = (gaussian_filter(rng.normal(size=line.shape), (.5, 9)) > .52).astype(np.float32)
    # Bright worn metal just inside the dark contour.
    dark = gaussian_filter((line < 1).astype(np.float32), 2.2)
    worn = np.clip((dark - .18) * 3, 0, 1) * (line == 1) * np.clip(gaussian_filter(rng.normal(size=line.shape), 5) * 14 + .35, 0, 1)
    metal = np.maximum(bare, np.maximum(worn, scratch * .4))
    specular("exoskeleton", 62 + 70 * metal, 30 + 80 * metal, 90 + 55 * metal)
    for scheme in SCHEMES:
        plate = muted(camo(points.reshape(-1, 3), used.ravel(), scheme, 7.4 * .12)).reshape(*line.shape, 3)
        plate = (plate * .8 + np.array(GUNMETAL) * .2) * .8  # Darker than the armor's plates, to stand out from the uniform.
        image = np.where(bare[..., None], np.array(STEEL, np.float32), plate) * (1 + brushed)[..., None]
        shine = np.maximum(worn * .9, scratch * .35)[..., None]
        image = (image * (1 - shine) + np.array((182, 186, 190)) * shine) * line[..., None]
        Image.fromarray(image.clip(0, 255).astype(np.uint8)).save(CACHE / f"exoskeleton_{scheme}.png")


def paint_armor():
    """Camouflage on the black cloth, and a darker, muted version of it on the white plates."""
    from PIL import Image
    from scipy.ndimage import binary_dilation, binary_opening, distance_transform_edt, gaussian_filter
    import infantry_camo as C
    a = dict(np.load(CACHE / "heavy_soldier.npz"))
    half = C.SIZE // 2
    old = np.zeros((C.SIZE, C.SIZE, 3), np.float32)
    cloth, glass = np.zeros((C.SIZE, C.SIZE), bool), np.zeros((C.SIZE, C.SIZE), bool)
    uv = a["uv"].copy()
    for k, index in enumerate((0, 2, 3)):
        tile = np.asarray(image_of("heavy_soldier", index)).astype(np.float32)
        dark = binary_opening(gaussian_filter(tile.max(-1), 1.5) < 24, iterations=9)
        visor = np.zeros(dark.shape, bool)
        if index == 2:
            visor = binary_opening((tile[..., 0] > 30) & (tile[..., 0] > 2 * tile[..., 2] + 12), iterations=4)
            visor = binary_dilation(visor, iterations=12)
            dark &= ~binary_dilation(visor, iterations=48)
            # Black glass. The amber also bleeds into the pixels around it.
            amber = binary_dilation(visor, iterations=30) & (tile[..., 0] > 1.25 * tile[..., 2] + 6)
            grey = tile.mean(-1, keepdims=True)
            tile = np.where(visor[..., None], np.array((5, 6, 8)) + grey * .04, np.where(amber[..., None], grey, tile))
        x, y = k % 2 * half, k // 2 * half
        old[y:y + half, x:x + half] = np.asarray(Image.fromarray(tile.astype(np.uint8)).resize((half, half), Image.LANCZOS))
        for mask, part in ((cloth, dark), (glass, visor)):
            mask[y:y + half, x:x + half] = np.asarray(Image.fromarray(part).resize((half, half)))
        own = a["piece"] == k
        uv[own] = (np.clip(a["uv"][own] % 1.000001, .002, .998) + [k % 2, k // 2]) / 2
    a["uv"] = uv
    np.savez(CACHE / "heavy_soldier_ready.npz", **a)
    points, used, line, _ = bake(a["p"], a["tri"], uv, .03)
    light = old.max(-1)
    # White paint, without the dark insets and the visor. Its dents and panel lines stay.
    plate = np.clip((gaussian_filter(light, .7) - 48) / 40, 0, 1) * ~cloth * ~glass
    relief = np.clip(light / 185, .3, 1.12) ** .6
    soft = gaussian_filter(cloth.astype(np.float32), .8)[..., None]
    shade = (.68 + .32 * np.clip(distance_transform_edt(cloth) / 9, 0, 1))[..., None]
    contour = np.where((plate > .5) | (line == 1), line, .8)
    outline = 1 - .5 * np.clip(gaussian_filter(((plate > .5) ^ binary_dilation(plate > .5, iterations=1)).astype(np.float32), .6) * 1.6, 0, 1)
    specular("heavy_soldier", np.where(glass, 120, np.where(cloth, 22, 52)), np.where(glass | cloth, 0, 28), np.where(glass, 190, np.where(cloth, 25, 80)))
    for scheme in SCHEMES:
        colour = camo(points.reshape(-1, 3), used.ravel(), scheme, 7.4 * .12).reshape(old.shape)
        image = old * (1 - plate[..., None]) + muted(colour) * relief[..., None] * plate[..., None]
        image *= (np.where(cloth, 1, contour) * np.where(cloth, 1, outline))[..., None]
        image = image * (1 - soft) + colour * shade * soft
        Image.fromarray(image.clip(0, 255).astype(np.uint8)).save(CACHE / f"heavy_soldier_{scheme}.png")
    print("painted plates cover", f"{(plate > .5)[used].mean():.0%}, cloth {cloth[used].mean():.0%}")


# --- Shape for the game ----------------------------------------------------------------

def shape(*names):
    """Outward faces and hard-edged normals for each corner, as the previews show them."""
    import bpy
    for name in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        a = dict(np.load(CACHE / f"{name}_ready.npz"))
        data = bpy.data.meshes.new("gear")
        data.from_pydata(a["p"].tolist(), [], a["tri"].tolist())
        layer = data.uv_layers.new()
        layer.data.foreach_set("uv", a["uv"].astype(float).ravel())
        gear = bpy.data.objects.new("gear", data)
        bpy.context.scene.collection.objects.link(gear)
        bpy.context.view_layer.objects.active = gear
        gear.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
        assert all(len(f.vertices) == 3 for f in data.polygons)
        corner = np.array([l.vertex_index for l in data.loops])
        np.savez(CACHE / f"{name}_shape.npz", p=a["p"][corner], n=np.array([tuple(c.vector) for c in data.corner_normals]),
                 uv=np.array([tuple(l.uv) for l in data.uv_layers.active.data]), weight=a["weight"][corner], bones=a["bones"])
        print("DONE shape", name)


def proof(*names):
    """Render installed meshes the way the game shows them, with hidden back faces."""
    import bpy
    from mathutils import Vector
    sys.path.insert(0, str(ROOT / "agent_tools"))
    io = importer()
    for name in names:
        path = UNITS / name
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        io.import_meshfile(str(path), join_materials=False)
        parts = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons) > 20]
        for obj in [o for o in scene.objects if o.type == "MESH" and o not in parts]:
            obj.hide_render = True  # The box that takes mouse clicks.
        import re
        textures = [t.decode() for t in re.findall(rb"diffs.{8}([\w.]+\.dds)", path.read_bytes(), re.S)]
        for obj, texture in zip(parts, textures):
            paint = bpy.data.materials.new("paint")
            paint.use_nodes = True
            nodes, links = paint.node_tree.nodes, paint.node_tree.links
            shader = nodes["Principled BSDF"]
            shader.inputs["Roughness"].default_value = .6
            image = nodes.new("ShaderNodeTexImage")
            image.image = bpy.data.images.load(str(next(UNITS.rglob(texture))))
            links.new(image.outputs[0], shader.inputs["Base Color"])
            clear, mix, side = nodes.new("ShaderNodeBsdfTransparent"), nodes.new("ShaderNodeMixShader"), nodes.new("ShaderNodeNewGeometry")
            links.new(side.outputs["Backfacing"], mix.inputs[0])
            links.new(shader.outputs[0], mix.inputs[1])
            links.new(clear.outputs[0], mix.inputs[2])
            links.new(mix.outputs[0], nodes["Material Output"].inputs[0])
            obj.data.materials.clear()
            obj.data.materials.append(paint)
        io.import_animfile(str(CLIPS / MARCH))
        scene.frame_set(9)
        for energy, turn in ((3.2, (.75, -.3, -.4)), (1.1, (1.0, .2, 2.6))):
            sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
            sun.data.energy, sun.rotation_euler = energy, turn
            scene.collection.objects.link(sun)
        scene.world = bpy.data.worlds.new("world")
        scene.world.use_nodes = True
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.55, .6, .68, 1)
        camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        scene.collection.objects.link(camera)
        scene.camera = camera
        camera.data.type, camera.data.ortho_scale, camera.data.clip_end = "ORTHO", 9, 200
        scene.render.engine, scene.view_settings.view_transform = "CYCLES", "Standard"
        scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.transparent_max_bounces = 6, True, 16
        scene.render.threads_mode, scene.render.threads = "FIXED", max(2, (os.cpu_count() or 8) // 4 - 1)
        scene.render.resolution_x, scene.render.resolution_y = 380, 480
        for k, turn in enumerate((-.6, 2.5)):
            d = Vector((math.sin(turn), -math.cos(turn), .2)).normalized()
            camera.rotation_euler, camera.location = (-d).to_track_quat("-Z", "Y").to_euler(), Vector((0, 0, 3.7)) + d * 60
            scene.render.filepath = str(CACHE / f"proof_{path.stem}_{k}.png")
            bpy.ops.render.render(write_still=True)
        print("DONE proof", name, len(parts), "parts", textures)


# --- Render -----------------------------------------------------------------------------

LOOKS = {"generic": ("generic.mesh", "generic_{}.png"), "katzen": ("katzen.mesh", "katzen_{}.png"), "pickelhaube": ("katzen_pickelhaube.mesh", "katzen_pickelhaube_{}.png"),
         "loxian": (SOURCES / "loxian/loxian_infantry.mesh", "loxian_{}.png"), "sobaki": (SOURCES / "sobaki/sobaki_infantry.mesh", "sobaki_{}.png"),
         "solakean": (CLIPS / "western_european_infantry.mesh", "solakean_{}.png"),
         "roqualian": (UNITS / "infantry_roqualian/lok_roqualian_infantry.mesh", None)}
M16, COIL = (UNITS / "weapons/lok_m16.mesh", None), (RIFLES / "coilgun_source.mesh", RIFLES / "coilgun_atlas.png")
IDLE, MARCH = "GER_infantry_idle_mg.anim", "GER_infantry_moving_mg.anim"
TITLES, PICTURES = {}, {}


def picture(name, title, body, gear, texture, gun, scale=1.0, clip=IDLE, frame=1, zoom=None, truck=None):
    TITLES[name] = title
    PICTURES[name] = dict(body=body, gear=gear, texture=texture, gun=gun, scale=scale, clip=clip, frame=frame, zoom=zoom, truck=truck)


def worn(name, title, look, scheme, tier, **more):
    """A soldier with the exoskeleton, or the power armor when there is no look."""
    if tier == "exo":
        picture(name, title, (look, None if look == "roqualian" else scheme), f"exoskeleton_{look}_ready.npz", f"exoskeleton_{scheme}.png", M16, **more)
    else:
        picture(name, title, None, "heavy_soldier_ready.npz", f"heavy_soldier_{scheme}.png", COIL, **more)


for _look, _scheme, _title in (("generic", "woodland", "Generic, woodland"), ("katzen", "grey", "Katzen, grey nations"), ("pickelhaube", "imperial", "Katzen, imperial"),
                               ("loxian", "desert", "Loxian, desert"), ("sobaki", "tundra", "Sobaki, snow"), ("solakean", "woodland", "Solakean, woodland"), ("roqualian", "grey", "Roqualian")):
    worn(f"exo_{_look}", _title, _look, _scheme, "exo")
worn("exo_z_close", "Close", "generic", "woodland", "exo", zoom=(10.5, 4.6))
worn("exo_z_march1", "Marching", "generic", "woodland", "exo", clip=MARCH, frame=6)
worn("exo_z_march2", "Marching, Katzen", "katzen", "grey", "exo", clip=MARCH, frame=16)
for _scheme, _title in (("woodland", "Woodland"), ("desert", "Desert"), ("tundra", "Snow"), ("grey", "Grey nations"), ("imperial", "Imperial blue")):
    worn(f"armor_{_scheme}", _title, None, _scheme, "armor")
worn("armor_z_close", "Close", None, "woodland", "armor", zoom=(10.5, 4.6))
worn("armor_z_helmet1", "Helmet, woodland", None, "woodland", "armor", zoom=(5.2, 6.5))
worn("armor_z_helmet2", "Helmet, imperial", None, "imperial", "armor", zoom=(5.2, 6.5))
worn("motorized_1", "Exoskeleton, woodland", "generic", "woodland", "exo", truck="woodland")
worn("motorized_2", "Exoskeleton, imperial", "pickelhaube", "imperial", "exo", truck="grey")
worn("motorized_3", "Power armor, desert", None, "desert", "armor", truck="desert")
worn("motorized_4", "Power armor, grey nations", None, "grey", "armor", truck="grey")


def render(*names):
    """Several pictures in one process, which loads Blender only once."""
    for name in names:
        render_one(name)


def render_one(name):
    import bpy
    from mathutils import Matrix, Vector
    io = importer()
    job = PICTURES[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    shown = []

    def material(texture, gloss=.12):
        paint = bpy.data.materials.new("paint")
        paint.use_nodes = True
        shader = paint.node_tree.nodes["Principled BSDF"]
        shader.inputs["Roughness"].default_value, shader.inputs["Specular IOR Level"].default_value = .62, gloss
        shader.inputs["Base Color"].default_value = (.035, .037, .04, 1)
        if texture:
            node = paint.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = bpy.data.images.load(str(texture))
            paint.node_tree.links.new(node.outputs[0], shader.inputs["Base Color"])
        return paint

    def bake(obj, place, paint):
        graph = bpy.context.evaluated_depsgraph_get()
        data = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), depsgraph=graph)
        data.transform(place @ obj.matrix_world)
        data.materials.clear()
        data.materials.append(paint)
        shown.append(data)

    look, scheme = job["body"] or ("generic", None)
    mesh, texture = LOOKS[look]
    io.import_meshfile(str(mesh if isinstance(mesh, Path) else SOLDIERS / mesh), join_materials=False)
    rig = next(o for o in scene.objects if o.type == "ARMATURE")
    bodies = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons) > 20]
    a = dict(np.load(CACHE / job["gear"]))  # A dict, or every access reads the file again.
    data = bpy.data.meshes.new("gear")
    data.from_pydata(a["p"].tolist(), [], a["tri"].tolist())
    layer = data.uv_layers.new()
    layer.data.foreach_set("uv", np.stack([a["uv"][..., 0], 1 - a["uv"][..., 1]], -1).ravel())
    gear = bpy.data.objects.new("gear", data)
    scene.collection.objects.link(gear)
    for k, bone in enumerate(a["bones"]):
        group = gear.vertex_groups.new(name=str(bone))
        for i in np.nonzero(a["weight"][:, k])[0]:
            group.add([int(i)], float(a["weight"][i, k]), "REPLACE")
    # Clean outward normals with hard plate edges.
    bpy.context.view_layer.objects.active = gear
    gear.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38))
    modifier = gear.modifiers.new("rig", "ARMATURE")
    modifier.object = rig
    io.import_animfile(str(CLIPS / job["clip"]))
    scene.frame_set(job["frame"])
    bpy.context.view_layer.update()
    grow = Matrix.Scale(job["scale"], 4)
    if job["body"]:
        for k, obj in enumerate(bodies):
            if scheme is None:
                paint = material(UNITS / "infantry_roqualian/roqualian_infantry_diffuse.dds")
            elif k and look == "pickelhaube":
                paint = material(SOLDIERS / f"katzen_helmet_{scheme}.png")
            else:
                paint = material(None if k else SOLDIERS / texture.format(scheme))
            bake(obj, grow, paint)
    bake(gear, grow, material(CACHE / job["texture"], .35))
    hand = rig.matrix_world @ rig.pose.bones["Right_Hand_node"].matrix
    old = set(scene.objects)
    if job["gun"]:
        io.import_meshfile(str(job["gun"][0]), join_materials=False)
    for obj in [o for o in scene.objects if o not in old and o.type == "MESH" and len(o.data.polygons) > 20]:
        bake(obj, grow @ hand, material(job["gun"][1]))
    if job["truck"]:
        # The places of truck and soldier in the base game's motorized frame.
        old = set(scene.objects)
        io.import_meshfile(str(CLIPS / FRAME), join_materials=False)
        bpy.context.view_layer.update()
        spots = {o.name.split(".")[0]: o.matrix_world.copy() for o in scene.objects if o not in old}
        for rig in [o for o in scene.objects if o not in old and o.type == "ARMATURE"]:
            spots |= {b.name: rig.matrix_world @ b.matrix_local for b in rig.data.bones}
        print("SPOTS", {k: tuple(round(v, 2) for v in m.translation) for k, m in spots.items()})
        for data in shown:
            data.transform(Matrix.Translation(spots["infantry"].translation))
        old = set(scene.objects)
        io.import_meshfile(str(RIFLES / "motorized.mesh"), join_materials=False)
        for obj in [o for o in scene.objects if o not in old and o.type == "MESH" and len(o.data.polygons) > 20]:
            bake(obj, Matrix.Translation(spots["vehicle"].translation), material(RIFLES / f"motorized_{job['truck']}.png"))
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj)
    spread = min(3.2, job["zoom"][0] * .25 + .6) if job["zoom"] else 6.6 if job["truck"] else 4.1
    for turn, x in ((.5, -spread), (math.pi + .5, spread)):
        for data in shown:
            obj = bpy.data.objects.new("shown", data)
            obj.rotation_euler, obj.location = (0, 0, turn), (x, 0, 0)
            scene.collection.objects.link(obj)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    d = Vector((0, -1, .22)).normalized()
    camera.data.type, camera.data.ortho_scale, camera.data.clip_end = "ORTHO", 16.2, 200
    camera.rotation_euler, camera.location = (-d).to_track_quat("-Z", "Y").to_euler(), Vector((0, 0, 4.75)) + d * 60
    if job["truck"]:
        camera.data.ortho_scale, camera.location = 27, Vector((0, 0, 4.4)) + d * 60
    if job["zoom"]:
        camera.data.ortho_scale, camera.location = job["zoom"][0], Vector((0, 0, job["zoom"][1])) + d * 60
    scene.camera = camera
    for energy, turn in ((3.2, (.75, -.3, -.4)), (1.1, (1.0, .2, 2.6))):
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy, sun.rotation_euler = energy, turn
        scene.collection.objects.link(sun)
    scene.world = bpy.data.worlds.new("world")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes["Background"]
    background.inputs[0].default_value, background.inputs[1].default_value = (.75, .8, .9, 1), .75
    scene.render.engine, scene.view_settings.view_transform = "CYCLES", "Standard"  # No shader compiling in each process.
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = "CPU", 8, True, 2
    scene.render.threads_mode, scene.render.threads = "FIXED", max(2, (os.cpu_count() or 8) // 4 - 1)
    scene.render.resolution_x, scene.render.resolution_y = 900, 620
    scene.render.filepath = str(CACHE / f"view_{name}.png")
    start = time.time()
    bpy.ops.render.render(write_still=True)
    print("DONE", name, "render", round(time.time() - start, 1), "s")


def sheet():
    from PIL import Image, ImageDraw
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for prefix, title, columns in (("exo", "Exoskeleton, tiers I and II", 2), ("armor", "Power armor, tiers III and IV", 2), ("motorized", "Power motorized", 2)):
        names = [n for n in PICTURES if n.startswith(prefix) and (CACHE / f"view_{n}.png").exists()]
        rows, top = math.ceil(len(names) / columns), 120  # Less sky.
        image = Image.new("RGB", (900 * columns, 60 + (620 - top) * rows), (102, 102, 68))
        draw = ImageDraw.Draw(image)
        draw.text((18, 12), title, fill="white", font_size=32)
        for k, name in enumerate(names):
            x, y = 900 * (k % columns), 60 + (620 - top) * (k // columns)
            image.paste(Image.open(CACHE / f"view_{name}.png").convert("RGB").crop((0, top, 900, 620)), (x, y))
            draw.text((x + 16, y + 10), TITLES[name], fill=(20, 24, 30), font_size=26)
        image.save(OUTPUT / f"proposal_{prefix}.png")
        print("Wrote", OUTPUT / f"proposal_{prefix}.png")


def blender(task):
    """One short Blender process for each task."""
    run = subprocess.run(["C:/Program Files/Blender Foundation/Blender 4.3/blender.exe", "-b", "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--", *task],
                         capture_output=True, text=True, errors="replace")
    if run.returncode:
        raise SystemExit(f"{task}\n{(run.stdout + run.stderr)[-2500:]}")
    return "\n".join(line for line in run.stdout.splitlines() if line.startswith(("DONE", "SPOTS")))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stages", nargs="+", choices=["extract", "fit", "paint", "shape", "render", "sheet"])
    parser.add_argument("--only", nargs="+", default=[""], help="starts of the model or picture names")
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    kinds = [k for k in KINDS if k.startswith(tuple(args.only))] or list(KINDS)
    with ThreadPoolExecutor(4) as pool:
        if "extract" in args.stages:
            print(*pool.map(blender, [*(["skeleton", n] for n in LOOKS), *(["extract", k] for k in kinds)]), sep="\n")
        for stage in ("fit", "paint"):
            if stage in args.stages:
                for kind in kinds:
                    globals()[stage](kind)
        if "shape" in args.stages:
            names = [f"exoskeleton_{look}" for look in LOOKS] + ["heavy_soldier"]
            print(*pool.map(blender, [["shape", *names[k::4]] for k in range(4)]), sep="\n")
        if "render" in args.stages:
            names = [n for n in PICTURES if n.startswith(tuple(args.only))]
            print(*pool.map(blender, [["render", *names[k::4]] for k in range(min(4, len(names)))]), sep="\n")
    if "sheet" in args.stages:
        sheet()


if __name__ == "__main__":
    if "bpy" in sys.modules:
        task = sys.argv[sys.argv.index("--") + 1:]
        globals()[task[0]](*task[1:])
    else:
        main()
