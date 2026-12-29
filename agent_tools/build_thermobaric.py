"""Thermobaric launchers on the mod's own tank hulls, and the two electromagnetic howitzers.

    python agent_tools/build_thermobaric.py [NAME ...]     source meshes, atlases and clips in the vehicle_camo cache
    python agent_tools/vehicle_camo.py prepare paint render sheet --only light_thermobaric medium_thermobaric heavy_thermobaric \\
        atomic_thermobaric em_howitzer em_spg
    python agent_tools/build_thermobaric.py --install      clips into gfx/models/units. install_camo.py installs the rest

The launcher is the turret of rran81's TOS-1A, https://sketchfab.com/3d-models/f78a5eb248ad4f70ba4baa8dc9f1b2a0, under Sketchfab's
Free Standard licence. Only the parts named TOS1A and TOSROCKET are used, never the T-72 below them. The download stays out of the
repository: put it at agent_tools/cache/tos1a/tos-1a.glb. The electromagnetic guns are Solarius' railgun, CC BY-SA 4.0, so these two
meshes carry that licence as well. Everything else comes from vehicles that the mod already has.
Coordinates are those of build_spg.py: x sideways, y up, z towards the rear.
"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent_tools"))
# build_spg.py builds the names after "--" when it is loaded, so hide them meanwhile.
_argv, sys.argv = sys.argv, sys.argv[:1] + ["--"]
import build_spg as S
sys.argv = _argv

CACHE, TOS = S.CACHE, ROOT / "agent_tools/cache/tos1a/tos-1a.glb"
# Place of the launcher's hinge in the source, at its rear end, and the height of its turret plate.
HINGE, PLATE = (0, 1.50, 2.45), 1.11
# hull: donor, bones to leave out, ring on its deck. size scales the launcher sideways, up and along.
# ram: two telescoping rams, hinged on the turret at foot and under the box at head, (up, rear) from the ring. They follow the box.
LAUNCHERS = {
    "light_thermobaric": dict(hull="light_tank", drop=(2,), ring=(0, 3.1, .3), size=(1.42, 1.42, 1.5), up=dict(idle=12, move=2, attack=24)),
    "medium_thermobaric": dict(hull="medium_tank", drop=(2, 3), ring=(0, 1.55, .1), size=(1.0, 1.0, 1.0), up=dict(idle=12, move=2, attack=24)),
    "heavy_thermobaric": dict(hull="heavy_tank", drop=(2, 3), ring=(0, 1.3, .3), size=(1.5, 1.06, 1.3), up=dict(idle=5, move=1, attack=20), ram=dict(x=1.66, foot=(.3, .3), head=(.93, -1.4))),
    "atomic_thermobaric": dict(hull="atomic_tank", drop=(1, 2), ring=(0, 2.08, .75), size=(1.66, 1.5, 1.5), up=dict(idle=12, move=2, attack=22)),
}
for _name, _spec in LAUNCHERS.items():
    _to = [r + (h - (PLATE if k == 1 else 0)) * s for k, (r, h, s) in enumerate(zip(_spec["ring"], HINGE, _spec["size"]))]
    S.SPG[_name] = dict(ring=_spec["ring"], trunnion=tuple(_to), up=_spec["up"], kick=.05)
# The salvo: frames of the clip at 20 per second, first shot, frames between shots and of a flight, and the tubes (column, row) in firing order.
SALVO = dict(frames=161, first=26, step=9, flight=20, tubes=((1, 2), (6, 1), (3, 0), (4, 2), (0, 1), (7, 0), (2, 1), (5, 2)))
IGNITION = .4  # Seconds from the impact to the burning of the fuel.
# In game units from the map position: where the enemy stands, and how far the nose of the hull reaches ahead in a fight. The
# launcher pulls back that far to give its target room, as the Riesigerkatzenpanzer and the blimp carrier do (user decision).
ENEMY, NOSE = 9.5, 1.0
SCALE = {"light_thermobaric": .5, "medium_thermobaric": 1.2, "heavy_thermobaric": 1.4, "atomic_thermobaric": 1.0}
S.SPG["em_howitzer"] = dict(ring=(0, .8, 3.7), trunnion=(0, 1.55, 3.7), up=dict(idle=18, move=3, attack=26), kick=.7)
S.SPG["em_spg"] = dict(ring=(0, 2.95, 2.2), trunnion=(0, 3.85, .4), up=dict(idle=12, move=4, attack=20), kick=.7)


class Model(S.Model):
    def triangles(self, donor, p, n, uv, tri, bone, move):
        """Triangles that are already chosen, with their place in the donor's texture."""
        import numpy as np
        used, faces = np.unique(tri, return_inverse=True)
        if donor not in self.tiles:
            self.tiles.append(donor)
        q = move(p[used].astype(float))
        self.put(q, n[used].astype(float), uv[used] + [self.tiles.index(donor), 0], faces.reshape(-1, 3), bone)
        print(f"  {donor}: {len(tri)} triangles, from {q.min(0).round(2)} to {q.max(0).round(2)}")

    def launcher(self, name):
        import numpy as np
        spec, d = LAUNCHERS[name], np.load(CACHE / "tos_model.npz")
        ring, size = np.array(spec["ring"]), np.array(spec["size"])
        place = lambda p: (p - [0, PLATE, 0]) * size + ring
        for part, bone in (("mount", "Turret"), ("box", "Gun"), ("tubes", "Gun")):
            keep = d["part"] == part
            self.triangles("tos_tubes" if part == "tubes" else "tos_box", d["p"], d["n"], d["uv"], d["tri"][keep], bone, place)
        for i, (x, y, z) in enumerate(rockets(name), 1):  # Hidden in their tubes until they fly.
            r, long = .1 * min(size[0], size[1]), .62 * size[2]
            self.tube([(z + long, r * .9), (z + long * .9, r), (z - long * .45, r), (z - long * .8, r * .6), (z - long, r * .12)], f"Rocket{i}", x, y, 10)

    def railgun(self, size, at):
        """The rifle as a cannon: without grip and sight, its place `at` is the middle of the receiver."""
        import numpy as np
        import vehicle_camo as V
        _, a = V.read_mesh(ROOT / "gfx/models/units/weapons/lok_railgun.mesh")
        p, tri = a["p"], a["tri"]
        part, middle = V.parts(p, tri), p[tri].mean(1)
        low, high = p[tri][..., 1].min(1), p[tri][..., 1].max(1)
        body = part == 0
        grip = (body | (part >= 4)) & (middle[:, 2] > -.75) & (low < .12)
        keep = ~grip & (part != 4) & ~(body & (high > .9))
        uv = a["u0"].copy()
        self.triangles("railgun", p, a["n"], uv, tri[keep], "Gun", S.fit(size, (0, .45, -.35), at))


def rockets(name):
    """Resting middles of the rockets that fly."""
    (x, y, z), (sx, sy, sz) = LAUNCHERS[name]["ring"], LAUNCHERS[name]["size"]
    return [(x + (column - 3.5) * .27 * sx, y + (2.475 - PLATE + (row - 1) * .28) * sy, z - .95 * sz) for column, row in SALVO["tubes"]]


def light_thermobaric(m):
    hull(m, "light_thermobaric")


def medium_thermobaric(m):
    hull(m, "medium_thermobaric")


def heavy_thermobaric(m):
    hull(m, "heavy_thermobaric")
    m.tiles[m.tiles.index("heavy_tank")] = "siege_hull"  # Without the bare patches that the tank's own turret hides.


def atomic_thermobaric(m):
    hull(m, "atomic_thermobaric")


def hull(m, name):
    spec = LAUNCHERS[name]
    m.add(spec["hull"], lambda k, lo, hi, b: b not in spec["drop"], "Root")
    (x, y, z), (sx, sy, sz) = spec["ring"], spec["size"]
    # A bolted ring closes the hole of the old turret.
    foot = 1.36 if "ram" in spec else 1.22  # The low launcher sits in a sloping collar.
    m.solid([[(x + r * sx * S.math.cos(t), y + h, z + r * sx * S.math.sin(t)) for t in [S.math.tau * k / 28 for k in range(28)]]
             for h, r in ((-.25 * sy, foot), (.0, 1.22), (.05 * sy, 1.14))], "Root")
    for k in range(14):
        t = S.math.tau * (k + .5) / 14
        cx, cz, b = x + 1.18 * sx * S.math.cos(t), z + 1.18 * sx * S.math.sin(t), .045 * sx
        m.box((cx - b, y, cz - b), (cx + b, y + .09 * sy, cz + b), "Root", False, .012)
    if "ram" in spec:
        foot, head = ((x, y + h, z + d) for h, d in (spec["ram"]["foot"], spec["ram"]["head"]))
        at = lambda share, side: tuple(f + (h - f) * share + (side * spec["ram"]["x"] if k == 0 else 0) for k, (f, h) in enumerate(zip(foot, head)))
        for side in (-1, 1):
            m.rod(at(0, side), at(.8, side), .115, "RamLow")
            m.rod(at(.74, side), at(.82, side), .14, "RamLow", False)
            m.rod(at(.15, side), at(1, side), .07, "RamHigh", False)
            for (_, py, pz), bone, low, high in ((at(0, side), "Turret", y - .02, 0), (at(1, side), "Gun", 0, y + spec["ram"]["head"][0] + .2)):
                px = x + side * spec["ram"]["x"]
                for cheek in (-1, 1):  # A fork on each side of the ram's eye, with the pin through both.
                    cx = px + cheek * .15
                    m.box((cx - .03, low or py - .11, pz - .15), (cx + .03, high or py + .11, pz + .15), bone, True, .012)
                m.rod((px - .21, py, pz), (px + .21, py, pz), .06, bone, False)
            px, fz = x + side * spec["ram"]["x"], z + spec["ram"]["foot"][1]
            m.box((px - .24, y - .08, fz - .24), (px + .24, y + .1, fz + .24), "Turret", True, .02)
    m.launcher(name)


def em_howitzer(m):
    """The railgun on the carriage of the Msta, with its power bank on the trails."""
    x, y, z = S.SPG["em_howitzer"]["trunnion"]
    m.add("artillery", lambda k, lo, hi, b: b == 0 and k not in (1, 10, 12, 15, 17) and not (lo[1] > 1.1 and lo[2] > 2.2 and hi[2] < 5), "Root")
    m.railgun((3.1, 1.25, 2.0), (x, y, z))
    m.box((-.5, y - .62, z - 1.6), (.5, y - .3, z + 1.1), "Gun")  # Cradle.
    for side in (-1, 1):
        m.box((side * .58 - .09, .75, z - .55), (side * .58 + .09, y + .18, z + .5), "Turret")
        m.tube([(z - 3.6, .075), (z - .7, .075), (z - .7, .11), (z + .6, .11)], "Gun", side * .3, y - .72, 12)
    m.box((-.62, .72, z + 1.5), (.62, 1.22, z + 3.0), "Root")
    for k in range(4):
        m.box((-.5, 1.2, z + 1.6 + k * .34), (.5, 1.32, z + 1.8 + k * .34), "Root", False, .03)


def em_spg(m):
    """The railgun in the Akatsiya's turret."""
    m.add("medium_spg", lambda k, lo, hi, b: b == 0 and not (lo[1] > 2.9 and lo[2] > -.75), "Root")
    m.tiles[-1] = "akatsiya_hull"  # build_spg.py paints all of the medium_spg tile, which would put camouflage on the tracks.
    m.add("medium_spg", lambda k, lo, hi, b: b == 0 and lo[1] > 2.9 and lo[2] > -.75, "Turret")
    m.railgun((3.3, 1.45, 2.1), S.SPG["em_spg"]["trunnion"])


def tiles():
    """Bakes like those of vehicle_camo.py for the launcher and the railgun, whose textures are ready made."""
    import io
    import json
    import struct
    import numpy as np
    import vehicle_camo as V
    from PIL import Image
    raw = TOS.read_bytes()
    size, = struct.unpack_from("<I", raw, 12)
    doc, blob = json.loads(raw[20:20 + size]), raw[28 + size:]
    for name, material in (("tos_box", "TOS1A"), ("tos_tubes", "TOSROCKET")):
        found = next(m for m in doc["materials"] if m["name"] == material)
        view = doc["bufferViews"][doc["images"][doc["textures"][found["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]["bufferView"]]
        start = view.get("byteOffset", 0)
        image = Image.open(io.BytesIO(blob[start:start + view["byteLength"]])).convert("RGB").resize((V.SIZE, V.SIZE), Image.LANCZOS)
        base = np.asarray(image).astype(np.float32)
        painted = np.ones(base.shape[:2], bool) if name == "tos_box" else base[..., 1] > base[..., 2] + 8
        # The rims of the tubes are lighter and the bores darker than in the source, so that the rows read at icon size.
        light = base.mean(-1)
        base = np.where((light > 50)[..., None], base * 1.35, base * .55)
        np.savez(CACHE / f"{name}_bake.npz", base=base.clip(0, 255).astype(np.uint8), painted=painted)
    shutil.copyfile(CACHE / "medium_spg_bake.npz", CACHE / "akatsiya_hull_bake.npz")
    # The Siegebreaker's hull: small bare or navy patches take the paint, and the track shoes on the ground do not.
    from scipy.ndimage import label
    store = dict(np.load(CACHE / "heavy_tank_bake.npz"))
    base, painted = store["base"].astype(int), store["painted"].copy()
    spots, count = label(~painted)
    small = np.bincount(spots.ravel(), minlength=count + 1) < 700 * (V.SIZE / 2048) ** 2
    small[0] = False
    painted |= small[spots] | (base[..., 2] > base[..., 0] + 6)
    ground = store["points"][..., 1] < .24
    painted &= ~ground
    base[ground] = np.array(V.METAL) * .75
    np.savez(CACHE / "siege_hull_bake.npz", base=base.astype(np.uint8), painted=painted)
    # The railgun has a stripe of colour for each part. Its grey housing takes the paint and the coloured marks stay.
    stripes = np.asarray(Image.open(CACHE / "railgun_atlas.png").convert("RGB").resize((V.SIZE, V.SIZE), Image.NEAREST)).copy()
    painted = np.isin(np.arange(V.SIZE) * 31 // V.SIZE, (0, 1, 24))[:, None].repeat(V.SIZE, 1)
    bright = stripes.max(-1) > 150
    dark = ~painted & ~bright
    stripes[dark] = (np.array(V.METAL) * .8).astype(np.uint8)
    np.savez(CACHE / "railgun_bake.npz", base=stripes, painted=painted)


def source():
    """Inside Blender: the launcher in PDX axes, with its smallest fittings left out and the others simplified."""
    import bpy
    import numpy as np
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(TOS))
    out = {k: [] for k in ("p", "n", "uv", "tri", "part")}
    count = 0
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and o.data.materials and o.data.materials[0].name in ("TOS1A", "TOSROCKET")]:
        parents, up = [], o.parent
        while up:
            parents.append(up.name)
            up = up.parent
        if any(p.startswith("Spade") for p in parents):  # The dozer blade belongs to the T-72.
            continue
        kind = "tubes" if o.data.materials[0].name == "TOSROCKET" else "box" if any(p.startswith("Axe_Canon") for p in parents) else "mount"
        world = o.matrix_world.copy()
        o.parent = None
        o.data = o.data.copy()
        o.data.transform(world)
        o.matrix_world.identity()
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=1e-4)
        bpy.ops.mesh.separate(type="LOOSE")
        bpy.ops.object.mode_set(mode="OBJECT")
        pieces = [q for q in bpy.context.selected_objects if q.type == "MESH"]
        keep = [q for q in pieces if kind == "tubes" or max(q.dimensions) > .16]
        bpy.ops.object.select_all(action="DESELECT")
        for q in keep:
            q.select_set(True)
        bpy.context.view_layer.objects.active = keep[0]
        if len(keep) > 1:
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        before = sum(len(f.vertices) - 2 for f in o.data.polygons)
        goal = {"mount": 1900, "box": 2300, "tubes": 900}[kind]
        if before > goal:
            change = o.modifiers.new("simple", "DECIMATE")
            change.ratio = goal / before
            bpy.ops.object.modifier_apply(modifier="simple")
        me = o.data
        me.calc_loop_triangles()
        uv = me.uv_layers.active.data
        for t in me.loop_triangles:
            for c, l in zip(t.vertices, t.loops):
                v = me.vertices[c].co
                out["p"].append((v.y, v.z, -v.x)), out["n"].append((t.normal.y, t.normal.z, -t.normal.x)), out["uv"].append((uv[l].uv.x, 1 - uv[l].uv.y))
            out["tri"].append((count, count + 1, count + 2)), out["part"].append(kind)
            count += 3
        print("BUILT", kind, before, "to", len(me.loop_triangles), "triangles")
    np.savez(CACHE / "tos_model.npz", **{k: np.array(v) for k, v in out.items()})


def blender(*names):
    import subprocess
    import vehicle_camo as V
    run = subprocess.run([str(V.BLENDER), "-b", "--python-exit-code", "1", "-P", __file__, "--", *names], capture_output=True, text=True, errors="replace")
    if run.returncode:
        raise SystemExit((run.stdout + run.stderr)[-3500:])
    print("\n".join(l for l in run.stdout.splitlines() if l.startswith("BUILT")))


UNITS = ("light_thermobaric", "medium_thermobaric", "heavy_thermobaric", "atomic_thermobaric", "em_howitzer", "em_spg")


def rigged(name):
    """Inside Blender: export a launcher with a bone for each rocket, its effect points and its clips."""
    import bpy
    import numpy as np
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx
    from mathutils import Matrix, Vector
    math, spec, store = S.math, S.SPG[name], np.load(CACHE / f"{name}_model.npz")
    size, resting = LAUNCHERS[name]["size"], [Vector((x, z, y)) for x, y, z in rockets(name)]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(store["p"][:, [0, 2, 1]].tolist(), [], store["tri"].tolist())  # PDX (x, up, rear) is (x, rear, up) here.
    corner = np.empty(len(mesh.loops), int)
    mesh.loops.foreach_get("vertex_index", corner)
    uv = store["uv"][corner].copy()
    uv[:, 1] = 1 - uv[:, 1]
    mesh.uv_layers.new().data.foreach_set("uv", uv.ravel())
    model = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(model)
    flying = [f"Rocket{i}" for i in range(1, len(resting) + 1)]
    parents = {"Root": None, "Turret": "Root", "Gun": "Turret", **{b: "Gun" for b in flying}}
    ram = LAUNCHERS[name].get("ram")
    if ram:
        parents |= {"RamLow": "Turret", "RamHigh": "Turret"}
    for b in parents:
        model.vertex_groups.new(name=b).add(np.nonzero(store["bone"] == b)[0].tolist(), 1, "REPLACE")
    bpy.context.view_layer.objects.active = model
    model.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for step in (lambda: bpy.ops.mesh.dissolve_degenerate(threshold=1e-5), lambda: bpy.ops.mesh.remove_doubles(threshold=2e-4), bpy.ops.mesh.quads_convert_to_tris):
        bpy.ops.mesh.select_all(action="SELECT")
        step()
    bpy.ops.mesh.delete_loose()
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.set_sharp_from_angle(angle=math.radians(35))
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material[pdx.PDX_SHADER] = "PdxMeshAdvanced"
    image = bpy.data.images.new(f"{name}.dds", 4, 4)
    image.filepath_raw, image.source = str(CACHE / f"{name}_atlas.dds"), "FILE"
    for slot in ("Base Color", "Normal", "Roughness"):
        node = material.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        material.node_tree.links.new(node.outputs[0], material.node_tree.nodes["Principled BSDF"].inputs[slot])
    mesh.materials.append(material)
    rig = bpy.data.objects.new("rig", bpy.data.armatures.new("rig"))
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for b, parent in parents.items():
        made = rig.data.edit_bones.new(b)
        made.head, made.tail = (0, 0, 0), (0, 1, 0)
        if parent:
            made.parent = rig.data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    model.parent = rig
    model.modifiers.new("Skin", "ARMATURE").object = rig

    def point(label, bone, place):
        node = bpy.data.objects.new(label, None)
        scene.collection.objects.link(node)
        node.parent, node.parent_type, node.parent_bone = rig, "BONE", bone
        bpy.context.view_layer.update()
        node.matrix_world = Matrix.Translation(place)
    ring, trunnion = (Vector((v[0], v[2], v[1])) for v in (spec["ring"], spec["trunnion"]))
    mouth, back = ring.y - 1.8 * size[2], ring.y + 1.85 * size[2]
    if ram:
        foot, head = (ring + Vector((0, d, h)) for h, d in (ram["foot"], ram["head"]))
    middle = sum((v.z for v in resting)) / len(resting)
    point("barrel", "Gun", (0, mouth, middle))
    point("back", "Gun", (0, back, middle))
    # The impacts lie spread over the target. Each rocket has its own.
    metre = 1 / SCALE[name]
    back_off = Matrix.Translation((0, max(0, -float(store["p"][store["bone"] == "Root"][:, 2].min()) - NOSE * metre), 0))
    impacts = [Vector((((i * 5) % 8 - 3.5) * .95, -ENEMY + ((i * 3) % 8 - 3.5) * .6, .12)) * metre for i in range(len(resting))]
    for i, (tube, hit) in enumerate(zip(resting, impacts), 1):
        point(f"barrel_{i}", "Gun", (tube.x, mouth, tube.z))
        point(f"impact_{i}", "Root", back_off.inverted() @ hit)  # The Root bone is back when it counts.
        point(f"tail_{i}", f"Rocket{i}", tube + Vector((0, .62 * size[2], 0)))
    bpy.context.view_layer.update()
    pdx.export_meshfile(str(CACHE / f"{name}_source.mesh"))
    scene.render.fps = 20

    def turn(pivot, degrees, axis="X"):
        return Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(degrees), 4, axis) @ Matrix.Translation(-pivot)

    def smooth(x):
        x = min(max(x, 0), 1)
        return x * x * (3 - 2 * x)
    shots, small = [SALVO["first"] + SALVO["step"] * i for i in range(len(resting))], Matrix.Scale(.001, 4)
    for clip, frames in {**S.CLIPS, "attack": SALVO["frames"]}.items():
        rig.animation_data_clear()
        scene.frame_start, scene.frame_end = 1, frames
        away = {}
        for i in range(frames):
            t, root, swing, up, shove = 2 * math.pi * i / (frames - 1), Matrix(), 0, spec["up"][clip], 0
            if clip == "idle":
                swing, up = 7 * math.sin(t), up + 2 * math.sin(2 * t)
            if clip == "move":
                root = Matrix.Translation((0, 0, .014 * math.sin(2 * t))) @ turn(Vector((0, 0, .5)), .35 * math.sin(t))
            if clip == "attack":  # Raise the launcher, ripple off the rockets, let it settle and lower it again.
                raised = smooth(i / (SALVO["first"] - 5)) * (1 - smooth((i - 128) / (frames - 1 - 128)))
                up = spec["up"]["idle"] + (up - spec["up"]["idle"]) * raised
                for k, shot in enumerate(shots):  # Each shot shoves the box back and rocks the hull, which swings out.
                    since = (i - shot) / 20
                    if since >= 0:
                        shove += math.exp(-since * 9)
                        root = turn(Vector((0, 0, .3)), -.75 * math.exp(-since * 3.2) * math.cos(since * 11)) @ root
                swing = 1.6 * raised * math.sin(2 * math.pi * i / 46) * smooth((128 - i) / 20)
                root = back_off @ root
            gun = turn(trunnion, -up + 1.1 * shove) @ Matrix.Translation((0, .05 * size[2] * shove, 0))
            places = {"Root": root, "Turret": turn(ring, swing, "Z"), "Gun": gun}
            held = root @ places["Turret"] @ gun
            if ram:  # The cylinder turns on its foot, the rod hangs on the box and points at the foot.
                lifted = gun @ head
                lean = (head - foot).rotation_difference(lifted - foot).to_matrix().to_4x4()
                places["RamLow"] = Matrix.Translation(foot) @ lean @ Matrix.Translation(-foot)
                places["RamHigh"] = Matrix.Translation(lifted) @ lean @ Matrix.Translation(-head)
            for k, (bone, shot, rest, hit) in enumerate(zip(flying, shots, resting, impacts)):
                places[bone] = Matrix()
                if clip != "attack" or i < shot:
                    continue
                if i == shot:  # Straight out of the tube, then over in an arc.
                    ahead = (held.to_3x3() @ Vector((0, -1, 0))).normalized()
                    away[bone] = (held @ rest, held @ rest + ahead * (hit - held @ rest).length * .55)
                if i < shot + SALVO["flight"]:
                    (start, bend), u = away[bone], ((i - shot) / SALVO["flight"]) ** 1.25
                    now = start * (1 - u) ** 2 + bend * 2 * u * (1 - u) + hit * u * u
                    along = (bend - start) * (1 - u) + (hit - bend) * u
                    world = Matrix.Translation(now) @ Vector((0, -1, 0)).rotation_difference(along).to_matrix().to_4x4() @ Matrix.Translation(-rest)
                    places[bone] = held.inverted() @ world
                elif i < frames - 6:  # Spent: too small to see, back in its tube. The last frames load a new one.
                    places[bone] = Matrix.Translation(rest) @ small @ Matrix.Translation(-rest)
            for b in parents:
                own = rig.pose.bones[b]
                own.matrix_basis = places[b]
                for prop in ("location", "rotation_quaternion", "scale"):
                    own.keyframe_insert(data_path=prop, frame=i + 1)
        scene.frame_set(1)
        pdx.export_animfile(str(CACHE / f"{name}_{clip}.anim"), frame_start=1, frame_end=frames)
    print("BUILT", name, len(mesh.polygons), "triangles, size", [round(d, 2) for d in model.dimensions])


def effects():
    """The salvo's own particles, in the table format of riesigerkatzenpanzer/effects.py, whose writer makes the files."""
    folder = str(ROOT / "agent_tools/riesigerkatzenpanzer")
    if folder not in sys.path:
        sys.path.insert(0, folder)
    import effects as E
    s, lit, up = E.s, IGNITION, (0, 180)
    E.FX.update({
        # A fuel-air blast: a low mist of fuel spreads, then all of it burns at once. The fire rolls outwards and up, the
        # pressure wave runs ahead of it over the ground, and a dark cap of smoke climbs out of the fire and stays.
        "fuel_air": [
            s("fuel", "cloud", 0, (232, 226, 208), 170, "haze", 26, .1, 260, (6.5, 2.5), (9, 9), up, (lit + .12, .06), (1.9, .5), force=("heavydrag",)),
            s("flash", "glow", 1, (255, 238, 200), 255, "fade", 2, .05, 40, (0, 0), (0, 0), (0, 0), (.2, .03), (10, 1), "burst", (0, 1, 0), start=lit),
            s("core", "fire04", 1, (255, 226, 160), 255, "fade", 14, .08, 175, (3, 1.5), (45, 45), up, (.42, .1), (3.4, .7), "burst", (0, .7, 0), ("heavydrag",), start=lit),
            s("dome", "flame", 1, (255, 138, 44), 235, "fade", 40, .12, 330, (6, 1.6), (42, 40), up, (.85, .2), (2.7, .6), "burst", (0, .4, 0), ("heavydrag", "rise"), grid=2, start=lit),
            s("roll", "fire03", 1, (255, 176, 96), 255, "fade", 30, .06, 500, (9.5, 1.5), (3, 3), up, (.6, .12), (1.7, .4), "burst", (0, .3, 0), ("heavydrag",), start=lit),
            s("climb", "fire03", 1, (255, 150, 74), 230, "fade", 18, .4, 45, (4.4, 1.2), (82, 8), up, (1.1, .25), (2.6, .6), "burst", (0, .6, 0), ("drag",), start=lit + .05),
            s("wave", "bubble_512", 1, (255, 232, 205), 120, "slowfade", 1, .05, 20, (0, 0), (0, 0), (0, 0), (.4, 0), (15, 0), "ring", (0, .25, 0), flat="ground", start=lit),
            s("dust", "cloud_7", 0, (196, 172, 136), 150, "puff", 36, .06, 600, (14, 2), (3, 3), up, (1.3, .3), (1.7, .5), force=("heavydrag",), start=lit + .03),
            s("smoke", "cloud_2", 0, (62, 53, 47), 190, "puff", 20, .7, 29, (3.4, 1), (78, 12), up, (3, .6), (2.7, .7), pos=(0, .6, 0), force=("drag", "rise"), start=lit + .3),
            s("cap", "cloud_2", 0, (78, 66, 57), 200, "puff", 14, .25, 56, (1.7, .5), (8, 20), up, (3.2, .6), (3, .7), pos=(0, 3, 0), force=("drag", "rise"), start=lit + .55),
            s("burning", "flame", 1, (255, 128, 40), 170, "fade", 18, 1.5, 12, (.5, .3), (80, 10), up, (.6, .15), (1.2, .4), force=("rise",), grid=2, ball=((1.1, .9), (0, 2)), start=lit + .4)],
        "launch_flash": [
            s("flash", "glow", 1, (255, 200, 124), 255, "fade", 2, .05, 40, (1, 0), (0, 0), (0, 0), (.2, .03), (2.6, .3), "burst"),
            s("smoke", "cloud_2", 0, (214, 210, 204), 130, "puff", 7, .12, 58, (2.6, 1.4), (0, 24), (0, 24), (1.3, .3), (1.4, .4), force=("drag", "rise"))],
        "backblast": [  # Leaves towards the rear.
            s("flame", "fire04", 1, (255, 190, 110), 230, "fade", 5, .06, 85, (7, 3), (0, 10), (180, 10), (.2, .05), (1.2, .3), "burst"),
            s("smoke", "cloud_2", 0, (206, 201, 194), 135, "puff", 10, .14, 72, (6, 2.5), (-4, 12), (180, 16), (1.7, .4), (1.7, .5), force=("heavydrag", "rise"))],
        "rocket_motor": [
            s("motor", "glow", 1, (255, 180, 90), 255, "fade", 30, SALVO["flight"] / 20 - .05, 30, (0, 0), (0, 0), (0, 0), (.1, .02), (1.3, .2)),
            s("trail", "cloud", 0, (230, 226, 219), 165, "puff", 48, SALVO["flight"] / 20 - .05, 50, (.3, .2), (0, 90), up, (1.1, .25), (.85, .25), world=True)],
    })
    return E, ("fuel_air", "launch_flash", "backblast", "rocket_motor")


def events():
    """The salvo as (seconds, node, effect, sound)."""
    lines = []
    for i in range(1, len(SALVO["tubes"]) + 1):
        shot = (SALVO["first"] + SALVO["step"] * (i - 1)) / 20
        hit = shot + SALVO["flight"] / 20
        lines += [(shot, f"barrel_{i}", "launch_flash", "missile_fire"), (shot, "back", "backblast", None), (shot, f"tail_{i}", "rocket_motor", None),
                  (hit, f"impact_{i}", "fuel_air", None), (hit + IGNITION, f"impact_{i}", None, "explosion_fuel_small" if i % 3 else "explosion_large")]
    return sorted(lines, key=lambda line: line[0])


def entity(name):
    """The attack states for the salvo."""
    lines = "".join(f"\t\tevent = {{ time = {t:.2f}" + (f' node = "{node}" particle = "lok_thermobaric_{effect}_particle" keep_particle = yes' if effect else "")
                    + (f' sound = {{ soundeffect = "{sound}" }}' if sound else "") + " }\n" for t, node, effect, sound in events())
    return "".join(f'\tstate = {{ name = "{state}" animation = "attack" animation_blend_time = 0.3\n{lines}\t}}\n' for state in ("attack", "defend", "support_attack"))


def install(names):
    import unit_layout as L
    E, own = effects()
    for effect in own:
        text = E.asset(effect).replace("lok_riesiger_", "lok_thermobaric_")
        (ROOT / f"gfx/particles/vehicles/lok_thermobaric_{effect}.asset").write_bytes(text.replace("\n", "\r\n").encode())
    listed = "".join(f'\tpdxparticle = {{\n\t\tname = "lok_thermobaric_{e}_particle"\n\t\ttype = "lok_thermobaric_{e}_file"\n\t\tscale = 1\n\t}}\n' for e in own)
    (L.ENTITIES / "lok_thermobaric_effects.gfx").write_bytes(f"objectTypes = {{\n{listed}}}\n".replace("\n", "\r\n").encode())
    for name in names:
        folder = L.model(name).parent
        folder.mkdir(parents=True, exist_ok=True)
        for clip in S.CLIPS:
            shutil.copyfile(CACHE / f"{name}_{clip}.anim", folder / f"lok_{name}_{clip}.anim")
        if name in LAUNCHERS:
            file = L.entity_file(name, ".asset")
            text = file.read_bytes().decode().replace("\r\n", "\n")
            start, end = text.index('\tstate = { name = "attack"'), text.index("\tscale = ")
            text = text[:start] + entity(name) + text[end:]
            text = re.sub(r"(animation_blend_time = )[\d.]+", r"\g<1>0", text)  # Otherwise it slides back without its tracks turning.
            file.write_bytes(text.replace("\n", "\r\n").encode())


def main():
    names = [n for n in sys.argv[1:] if n != "--install"] or list(UNITS)
    if "--install" in sys.argv:
        return install(names)
    if not (CACHE / "tos_model.npz").exists():
        blender("source")
    tiles()
    for name in names:
        print(name)
        model = Model()
        globals()[name](model)
        model.save(name)
    blender(*names)


if "--" in sys.argv:
    for unit in sys.argv[sys.argv.index("--") + 1:]:
        source() if unit == "source" else rigged(unit) if unit in LAUNCHERS else S.build(unit)
elif __name__ == "__main__":
    main()
