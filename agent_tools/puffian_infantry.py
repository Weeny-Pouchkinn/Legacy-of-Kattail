"""Prototype of the Puffian soldier: a small mushroom in a glass helmet, four arms and four legs.

    python agent_tools/puffian_infantry.py            build, paint, pose and render everything
    python agent_tools/puffian_infantry.py --quick    stills only
    python agent_tools/puffian_infantry.py --clips    only the clips, with the shading of the last run
    python agent_tools/puffian_infantry.py --install  write the game files (then see "For fitted infantry" in file_layout.md)
    python agent_tools/puffian_infantry.py --camo     sheets of the camouflage colours, alone and beside vehicles and guns

Nothing is installed. Output goes to agent_tools/output/puffian (Puffian.blend, textures, previews).
All shapes and paint are made here from the portraits in gfx/leaders/large_portraits/generic/species_6.
The M16 is the mod's own model, the pistol is the base game's, the grenade is LonesomeDucky's Mk2 (CC0).
Units are game units, z is up, front is -y, the soldier's right is -x.
Limbs are chains of bones with a fixed length, laid along a curve from the body to a target.
"""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "agent_tools/output/puffian"
UNITS = ROOT / "gfx/models/units"
SIZE = 1024
GAME = Path(os.environ.get("HOI4_ROOT", "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
PISTOL = GAME / "gfx/models/units/army_headquarters/GER_army_weapon_pistol.mesh", GAME / "gfx/models/units/army_headquarters/army_pistols_diffuse.dds"
GRENADE = ROOT / "agent_tools/model_sources/puffian/mk2_grenade_psx.glb"  # LonesomeDucky, CC0
# The game's camera looks down at 35 to 50 degrees, where a level cap hides the face. So he holds his head back,
# wears the cap further back still, and has a bigger face, set a little higher.
HEAD_BACK, CAP_BACK, CAP_SIZE, FACE_SIZE, FACE_UP = 14, 20, 1., 1.3, .09
RIFLE = .72  # Size of the M16 beside the human's.
CAPS = {"red": (.80, .17, .14), "orange": (.86, .42, .10), "blue": (.24, .30, .78)}
CAMO = ("woodland", "desert", "tundra", "grey")  # Colours are SCHEMES in vehicle_camo.py
GROUND = {"plain": (.23, .24, .22), "woodland": (.20, .23, .12), "desert": (.50, .39, .23), "tundra": (.66, .69, .70), "grey": (.19, .20, .20)}
# The units in which the game shows a soldier beside something, with the places and sizes of its transport and gun frames:
# model, size, its place and turn (x, forward, degrees), place of the soldier, what he holds, clip.
# Tanks and cars show no soldier. Anti-tank is the soldier alone. The M16 is the gun of every soldier in a frame.
BESIDE = 1.1  # He is wide, so he stands further out than a human, as the giants do in species_infantry.py.
IDLE, FIGHT = ((.07, -1.26, 26.6), (1.89, 0)), ((-.37, -2.61, 54.8), (0, 0))
SCENES = {
    "Motorized": ("motorized", .42, *IDLE, "rifle", "idle"), "Motorized, firing": ("motorized", .42, *FIGHT, "rifle", "attack"),
    "Mechanized": ("mechanized", .42, *IDLE, "rifle", "idle"), "Mechanized, firing": ("mechanized", .42, *FIGHT, "rifle", "attack"),
    "Artillery": ("artillery", 1., (-.86, 1.5, 0), (.99, -.81), "rifle", "idle"),
    "Anti-air": ("anti_air", 1.6, (-2.91, 0, 0), (.99, -.81), "rifle", "idle"),  # Its own clip moves it off the gun's place
    "Anti-tank 1 to 3, RPG-7": (None, 1., None, (0, 0), "rpg7", "attack"), "Anti-tank 4, railgun": (None, 1., None, (0, 0), "railgun", "attack")}
FPS = 30
# attack is fired standing still (the game's defend), charge while walking (the game's attack), training is push-ups.
CLIPS = {"idle": 75, "move": 30, "attack": 60, "charge": 60, "training": 96, "retreat": 24, "death": 60}
JOBS = ("stills", *CLIPS, "lineup")  # Rendered side by side, after the shading is baked.


def blender_side():
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
    from bl_ext.user_default.io_pdx_mesh.pdx_blender import blender_import_export as pdx
    d = np.load(OUT / "model.npz")
    job = sys.argv[sys.argv.index("--") + 1]
    names, parent, joint = [str(n) for n in d["names"]], d["parent"], d["joint"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS

    def load(path, name):
        old = set(bpy.data.objects)
        pdx.import_meshfile(str(path), join_materials=False)
        new = [o for o in bpy.data.objects if o not in old]
        for o in new:
            if o.type == "MESH" and len(o.data.polygons) > 20:  # Not the collision box.
                o.name = name
            else:
                o.hide_render = True
        return new
    # Before our own skeleton exists, or the importer mixes the two up.
    human = load(UNITS / "infantry_human/lok_generic_infantry.mesh", "human") if job == "lineup" else []

    def material(name, image, alpha=False, rough=.75):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        tree = mat.node_tree
        shader = tree.nodes["Principled BSDF"]
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        tree.links.new(node.outputs[0], shader.inputs["Base Color"])
        shader.inputs["Roughness"].default_value = rough
        mat.use_backface_culling = True
        if alpha:
            tree.links.new(node.outputs[1], shader.inputs["Alpha"])
            mat.surface_render_method = "BLENDED"
        return mat

    def build(name, key, mat):
        v, f, uv, w = (d[f"{key}_{k}"] for k in ("v", "f", "uv", "w"))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(v.tolist(), [], f.tolist())
        mesh.uv_layers.new().data.foreach_set("uv", uv.reshape(-1).astype("f4"))
        mesh.polygons.foreach_set("use_smooth", [True] * len(f))
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        for i, bone in enumerate(names):
            group = obj.vertex_groups.new(name=bone)
            for k in np.nonzero(w[:, i])[0]:
                group.add([int(k)], float(w[k, i]), "REPLACE")
        return obj

    if job == "bake":
        # Soft contact shadows, baked in the rest pose where the limbs are clear of the body.
        body = build("puffian_body", "body", material("body", bpy.data.images.new("plain", 8, 8)))
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 64 if "--quick" in sys.argv else 256
        scene.world = bpy.data.worlds.new("World")
        scene.world.light_settings.distance = 1.1
        shade = bpy.data.images.new("shade", SIZE, SIZE)
        tree = body.data.materials[0].node_tree
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = shade
        tree.nodes.active = node
        bpy.context.view_layer.objects.active = body
        body.select_set(True)
        bpy.ops.object.bake(type="AO", margin=6)
        np.save(OUT / "shade.npy", np.array(shade.pixels[:]).reshape(SIZE, SIZE, 4)[::-1, :, 0])
        return
    scene.world = bpy.data.worlds.new("World")
    camo = job[5:] if job.startswith("camo_") else None
    looks = ["red" if camo == "plain" else f"red_{camo}"] if camo else list(CAPS)
    skins = {look: material(f"puffian_{look}", bpy.data.images.load(str(OUT / f"puffian_{look}.png"))) for look in looks}
    body = build("puffian_body", "body", skins[looks[0]])
    glass = build("puffian_glass", "glass", material("glass", bpy.data.images.load(str(OUT / "puffian_glass.png")), True, .12))

    skinned = [body, glass]
    for key in ("pistol", "grenade"):
        skinned.append(build("puffian_" + key, key, material(key, bpy.data.images.load(str(OUT / f"{key}.png")), rough=.5)))

    rig = bpy.data.objects.new("puffian_rig", bpy.data.armatures.new("puffian_rig"))
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for i, name in enumerate(names):
        bone = rig.data.edit_bones.new(name)
        bone.head, bone.tail = joint[i], Vector(joint[i]) + Vector((0, .2, 0))
        bone.roll = 0
        if parent[i] >= 0:
            bone.parent = rig.data.edit_bones[names[parent[i]]]
    bpy.ops.object.mode_set(mode="OBJECT")
    for obj in skinned:
        obj.parent = rig
        obj.modifiers.new("Skin", "ARMATURE").object = rig

    rifle = next(o for o in load(UNITS / "weapons/lok_m16.mesh", "m16") if o.type == "MESH")
    rifle.parent, rifle.parent_type, rifle.parent_bone = rig, "BONE", "Right_Hand_node"
    bpy.context.view_layer.update()
    at = joint[names.index("Right_Hand_node")]
    rifle.matrix_world = Matrix.Translation(at) @ Matrix.Scale(RIFLE, 4)
    bpy.context.view_layer.update()

    rig.animation_data_create()
    order = [rig.pose.bones[n] for n in names]
    rest = [b.bone.matrix_local.copy() for b in order]
    for b in order:
        b.rotation_mode = "QUATERNION"
    for clip in CLIPS:
        poses = d["pose_" + clip]
        action = rig.animation_data.action = bpy.data.actions.new(clip)
        action.use_fake_user = True
        for frame, pose in enumerate(poses):
            world = [Matrix(m.tolist()) for m in pose]
            for i, b in enumerate(order):
                p = parent[i]
                local = world[i] if p < 0 else (rest[p].inverted() @ rest[i]).inverted() @ (world[p].inverted() @ world[i])
                if p < 0:
                    local = rest[i].inverted() @ world[i]
                spin = local.to_quaternion()
                if frame and spin.dot(b.rotation_quaternion) < 0:
                    spin.negate()
                b.location, b.rotation_quaternion = local.to_translation(), spin
                b.keyframe_insert("location", frame=frame)
                b.keyframe_insert("rotation_quaternion", frame=frame)

    def play(clip):
        rig.animation_data.action = bpy.data.actions[clip]
        if hasattr(rig.animation_data, "action_slot"):
            rig.animation_data.action_slot = bpy.data.actions[clip].slots[0]
        scene.frame_start, scene.frame_end = 0, CLIPS[clip] - 1

    # Studio
    ground = bpy.data.meshes.new("ground")
    ground.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    ground.transform(Matrix.Scale(20, 4))
    floor = bpy.data.objects.new("ground", ground)
    scene.collection.objects.link(floor)
    grey = bpy.data.materials.new("ground")
    grey.use_nodes = True
    grey.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.23, .24, .22, 1)
    grey.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    ground.materials.append(grey)
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.62, .68, .76, 1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = .55
    for energy, spin in ((3.2, (.75, .1, -.6)), (.9, (.9, 0, 2.3))):
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy, sun.data.angle, sun.rotation_euler = energy, .1, spin
        sun.data.use_shadow = energy > 1
        scene.collection.objects.link(sun)
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 24
    scene.view_settings.view_transform = "Standard"

    def shot(name, turn, rise=14, far=24, look=(0, 0, 3), lens=85, size=(520, 600), frame=0):
        a, e = np.radians(turn), np.radians(rise)
        way = Vector((np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)))
        camera.data.lens = lens
        camera.location = Vector(look) + way * far
        camera.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
        scene.render.resolution_x, scene.render.resolution_y = size
        scene.frame_set(frame)
        scene.render.filepath = str(OUT / "frames" / name)
        bpy.ops.render.render(write_still=True)

    if job == "stills":
        play("idle")
        for name, turn in (("front", 0), ("three", 32), ("side", 90), ("back", 205)):
            shot(f"view_{name}.png", turn, far=19)
        shot("view_face.png", -18, 6, 11, (0, 0, 4.3))
        shot("view_map.png", 25, 48, 19)  # About as steep as the game's camera
        shot("view_grenade.png", -35, 20, 6, (-2.1, -.9, 1.95), size=(500, 500))
        play("attack")
        shot("view_attack.png", 48, 12, 21, (0, -.8, 3.1), frame=8)
        play("move")
        shot("view_move.png", 60, 12, 19, frame=5)
        play("idle")
        scene.frame_set(0)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "Puffian.blend"), compress=True)
    elif job in CLIPS:
        play(job)
        for f in range(0, CLIPS[job], 2):
            low = job in ("training", "death")
            shot(f"{job}_{f:03}.png", -62 if job == "training" else 40, 16 if low else 14, 28 if low else 24, (0, .6 if job == "death" else -.5, 2.2 if low else 3.1), size=(380, 380), frame=f)
    elif camo:
        grey.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*GROUND[camo], 1)
        play("idle")
        shot(f"camo_{camo}_0.png", 0, 10, 19, (0, 0, 3.1), size=(400, 440))
        shot(f"camo_{camo}_1.png", 215, 12, 19, (0, 0, 3.1), size=(400, 440))
        shot(f"camo_{camo}_3.png", 25, 48, 20, (0, 0, 2.9), size=(400, 440))
        play("attack")
        shot(f"camo_{camo}_2.png", 48, 12, 21, (0, -.6, 3.1), size=(400, 440), frame=8)
        if camo == "plain":
            return
        sys.path.insert(0, str(ROOT / "agent_tools"))
        from species_infantry import read, surfaces

        def still(unit, name, colour):
            """A finished model in its rest pose. The importer mixes up several skeletons, so read the file directly."""
            mesh = next(m[1] for _, m in surfaces(read((UNITS / unit / f"lok_{name}.mesh").read_bytes())))
            v, n = mesh["p"].reshape(-1, 3)[:, [0, 2, 1]], mesh["n"].reshape(-1, 3)[:, [0, 2, 1]]
            tri, uv = mesh["tri"].reshape(-1, 3)[:, ::-1], mesh["u0"].reshape(-1, 2) * (1, -1) + (0, 1)
            data = bpy.data.meshes.new(name)
            data.from_pydata(v.tolist(), [], tri.tolist())
            data.uv_layers.new().data.foreach_set("uv", uv[tri].reshape(-1).astype("f4"))
            data.normals_split_custom_set_from_vertices(n.tolist())
            mat = material(name, bpy.data.images.load(str(UNITS / unit / f"lok_{name}_{colour}.dds")), rough=.6)
            mat.use_backface_culling = False
            data.materials.append(mat)
            obj = bpy.data.objects.new(name, data)
            scene.collection.objects.link(obj)
            return obj
        held = {"rifle": rifle}
        for name in ("rpg7", "railgun"):
            held[name] = gun = still("weapons", name, "diffuse")
            gun.parent, gun.parent_type, gun.parent_bone = rig, "BONE", "Right_Hand_node"
            rig.data.pose_position = "REST"
            bpy.context.view_layer.update()
            gun.matrix_world = Matrix.Translation(at) @ Matrix.Scale(RIFLE, 4)
            rig.data.pose_position = "POSE"
        for k, (unit, size, place, stand, weapon, clip) in enumerate(SCENES.values()):
            obj = still(unit, unit, camo) if unit else None
            if obj:
                obj.matrix_world = Matrix.Translation((place[0], -place[1], 0)) @ Matrix.Rotation(np.radians(place[2]), 4, "Z") @ Matrix.Scale(size, 4)
            rig.location = (stand[0] + (BESIDE if unit else 0), -stand[1], 0)
            for name, gun in held.items():
                gun.hide_render = name != weapon
            play(clip)
            middle = (0, 0, 2.9) if not unit else (.6, -.6, 2.6)
            shot(f"scene_{camo}_{k}.png", -34, 24, 24 if not unit else 36 if unit in ("artillery", "anti_air") else 29, middle, size=(520, 400))
            if obj:
                bpy.data.objects.remove(obj)
    elif job == "lineup":
        # Beside a human soldier, with other cap colours.
        play("idle")
        scene.frame_set(0)
        for o in human:
            if o.parent is None or o.parent not in human:
                o.location.x -= 5.2
        extra = []
        for k, cap in enumerate(("orange", "blue")):
            shift = bpy.data.objects.new("place", None)
            scene.collection.objects.link(shift)
            shift.location.x = 5 * (k + 1)
            copies = {}
            for o in (rig, *skinned, rifle):
                copies[o] = c = o.copy()
                if o is body:
                    c.data = o.data.copy()
                    c.data.materials[0] = skins[cap]
                scene.collection.objects.link(c)
            copies[rig].parent = shift
            for o in (*skinned, rifle):
                copies[o].parent = copies[rig]
                for m in copies[o].modifiers:
                    m.object = copies[rig]
            extra += [shift, *copies.values()]
        shot("view_lineup.png", 0, 10, 52, (2.4, 0, 3.4), size=(1500, 600))


if "bpy" in sys.modules or "--" in sys.argv:
    blender_side()
    sys.exit()

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

rng = np.random.default_rng(6)
A = lambda *a: np.array(a, float)
unit = lambda a: np.asarray(a, float) / np.linalg.norm(a)
X, Y, Z = np.eye(3)


def turn(axis, degrees):
    a, (x, y, z) = np.radians(degrees), unit(axis)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k


def swing(a, b):
    a, b = unit(a), unit(b)
    axis = np.cross(a, b)
    s = np.linalg.norm(axis)
    return np.eye(3) if s < 1e-9 else turn(axis, np.degrees(np.arctan2(s, a @ b)))


# --- Skeleton ---------------------------------------------------------------------------

ARM, LEG = .62, .45  # Length of one arm and one leg bone.
HOOK = {"ArmUR": .19, "ArmUL": .19, "ArmLR": .30, "ArmLL": .19}  # Radius of the curled hand
ARMS = {"ArmUR": (-1, A(-.74, -.12, 2.66)), "ArmUL": (1, A(.74, -.12, 2.66)), "ArmLR": (-1, A(-1.12, -.15, 1.90)), "ArmLL": (1, A(1.12, -.15, 1.90))}
LEGS = {"LegFR": (-1, -1), "LegFL": (1, -1), "LegBR": (-1, 1), "LegBL": (1, 1)}
names, parent, joint = ["root", "torso", "head"], [-1, 0, 1], [A(0, 0, 0), A(0, 0, 1.2), A(0, 0, 3.15)]


def bone(name, above, at):
    names.append(name)
    parent.append(names.index(above))
    joint.append(np.asarray(at, float))


for arm, (side, at) in ARMS.items():
    out = unit(A(side, -.25, 0))
    for k in range(4):
        bone(f"{arm}{k + 1}", f"{arm}{k}" if k else "torso", at + out * ARM * k)
    bone(f"{arm}_hand", f"{arm}4", at + out * ARM * 4)
HELD = {"Right_Hand_node": "ArmUR", "pistol_node": "ArmLL", "grenade_node": "ArmLR"}  # So he can put them down
for node, arm in HELD.items():
    bone(node, arm + "_hand", (0, 0, 0))
for leg, (sx, sy) in LEGS.items():
    out = unit(A(sx, sy * .95, 0))
    hip, way = out * .98 + A(0, 0, .80), unit(out * .8 - Z * .6)
    for k in range(3):
        bone(f"{leg}{k + 1}", f"{leg}{k}" if k else "torso", hip + way * LEG * k)
    bone(f"{leg}_foot", f"{leg}3", hip + way * LEG * 3)
I = {n: i for i, n in enumerate(names)}


def hand_frame(side, along, axis):
    """Direction of the arm, side on which the hand curls, axis of what it holds."""
    axis = unit(axis)
    along = unit(along - axis * (along @ axis))
    return np.stack([along, -side * np.cross(axis, along), axis], 1)


REST = {arm: hand_frame(side, unit(A(side, -.25, 0)), Z) for arm, (side, _) in ARMS.items()}
GRIP = {arm: joint[I[arm + "_hand"]] + REST[arm][:, 1] * HOOK[arm] for arm in ARMS}
for node, arm in HELD.items():
    joint[I[node]] = GRIP[arm].copy()

# --- Shapes -----------------------------------------------------------------------------

RECTS = {  # x, y, width, height in the texture, y from the top
    "coat": (0, 0, 680, 330), "cap": (0, 330, 680, 230), "gills": (0, 560, 680, 90), "stalk": (0, 650, 680, 170), "veil": (0, 820, 680, 90),
    "sleeve": (680, 0, 172, 330), "trouser": (852, 0, 172, 330), "boot": (680, 330, 172, 120), "tip": (852, 330, 172, 120), "metal": (680, 450, 344, 60),
    "gold": (680, 510, 172, 60), "hair": (852, 510, 172, 60), "black": (680, 570, 86, 80), "wood": (852, 570, 172, 180),
    "glass": None}
parts = {"body": [], "glass": [], "pistol": [], "grenade": []}
grids = {}


def add(p, where, weight, outward, u=(0, 1), v=(0, 1), into="body"):
    """One grid of points, welded to itself. weight: a bone, or shares of all bones for each row."""
    n, m = p.shape[:2]
    grids.setdefault(where, p)
    uu, vv = np.meshgrid(np.linspace(*u, m), np.linspace(*v, n))
    if RECTS[where]:
        x, y, w, h = RECTS[where]
        uu, vv = (x + 2 + uu * (w - 4)) / SIZE, 1 - (y + 2 + vv * (h - 4)) / SIZE
    else:
        vv = 1 - vv
    uv = np.stack([uu, vv], -1).reshape(-1, 2)
    q = p.reshape(-1, 3)
    if isinstance(weight, str):
        w = np.zeros((len(q), len(names)))
        w[:, I[weight]] = 1
    else:
        w = weight if len(weight) == len(q) else np.repeat(weight, m, 0)
    a = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel()
    tri = np.vstack([np.stack([a, a + 1, a + m + 1], 1), np.stack([a, a + m + 1, a + m], 1)])
    _, first, new = np.unique(q.round(4), axis=0, return_index=True, return_inverse=True)
    new = new.ravel()
    t = new[tri]
    keep = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    tri, t = tri[keep], t[keep]
    s = q[first]
    normal = np.cross(s[t[:, 1]] - s[t[:, 0]], s[t[:, 2]] - s[t[:, 0]])
    middle = s[t].mean(1)
    if (normal * outward(middle)).sum() < 0:
        tri, t = tri[:, ::-1], t[:, ::-1]
    parts[into].append((s, t, uv[tri], w[first], where))


def pdx_model(path, texture):
    """The part of a game model that wears this texture: points (z up, front -y), normals, texture places, triangles, picture."""
    from species_infantry import read, sub, surfaces
    mesh = next(m[1] for _, m in surfaces(read(path.read_bytes())) if sub(m, "material")[0][1]["diff"][0].lower() == texture.name.lower())
    return mesh["p"].reshape(-1, 3)[:, [0, 2, 1]].astype(float), mesh["n"].reshape(-1, 3)[:, [0, 2, 1]], mesh["u0"].reshape(-1, 2).astype(float), mesh["tri"].reshape(-1, 3), Image.open(texture)


def glb_model(path):
    """The same for a .glb file with one picture. Sheets that are drawn from both sides get a second face."""
    import io
    import json
    import struct
    from scipy.spatial.transform import Rotation
    raw = path.read_bytes()
    size, = struct.unpack_from("<I", raw, 12)
    info, data = json.loads(raw[20:20 + size]), raw[28 + size:]

    def values(k):
        a = info["accessors"][k]
        view, width = info["bufferViews"][a["bufferView"]], {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        kind = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]]
        return np.frombuffer(data, kind, a["count"] * width, view.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, width)
    out, count = [], 0

    def visit(k, spin_, move):
        nonlocal count
        node = info["nodes"][k]
        move = move + spin_ @ A(*node.get("translation", (0, 0, 0)))
        spin_ = spin_ @ Rotation.from_quat(node.get("rotation", (0, 0, 0, 1))).as_matrix()
        for part in info["meshes"][node["mesh"]]["primitives"] if "mesh" in node else ():
            get = part["attributes"]
            q, n, uv = values(get["POSITION"]) @ spin_.T + move, values(get["NORMAL"]) @ spin_.T, values(get["TEXCOORD_0"]).astype(float)
            tri = values(part["indices"]).reshape(-1, 3).astype(int)
            out.append((q, n, uv, tri + count))
            count += len(q)
            if np.ptp(values(get["POSITION"]), axis=0).min() < 1e-5:
                out.append((q, -n, uv, tri[:, ::-1] + count))
                count += len(q)
        for child in node.get("children", ()):
            visit(child, spin_, move)
    for k in info["scenes"][info["scene"]]["nodes"]:
        visit(k, np.eye(3), A(0, 0, 0))
    q, n, uv, tri = (np.vstack(x) for x in zip(*out))
    view = info["bufferViews"][info["images"][0]["bufferView"]]
    picture = Image.open(io.BytesIO(data[view.get("byteOffset", 0):][:view["byteLength"]]))
    to_z = lambda x: x[:, [0, 2, 1]] * (1, -1, 1)
    return to_z(q), to_z(n), uv, tri, picture


def add_model(key, model, place, bone_name):
    """A finished model held in a hand. place turns its points into the hand's."""
    q, n, uv, tri, picture = model
    _, first, new = np.unique(np.hstack([q, n]).round(5), axis=0, return_index=True, return_inverse=True)
    t, v = new.ravel()[tri], place(q)[first]
    facing = np.cross(place(q)[tri[:, 1]] - place(q)[tri[:, 0]], place(q)[tri[:, 2]] - place(q)[tri[:, 0]])
    # A model can be mirrored on its way here, so go by its own normals.
    away = place(q + n * 1e-3) - place(q)
    if (facing * away[tri[:, 0]]).sum() < 0:
        t, tri = t[:, ::-1], tri[:, ::-1]
    parts[key].append((v, t, (uv * (1, -1) + (0, 1))[tri], share([{bone_name: 1}] * len(v)), key))
    clear = np.asarray(picture.convert("RGBA"))[..., 3]
    at = (np.clip(uv[tri].mean(1) % 1, 0, .999) * clear.shape[::-1]).astype(int)
    print(f"{key}: {(clear[at[:, 1], at[:, 0]] < 128).sum()} of {len(tri)} triangles see-through in the middle")
    picture.convert("RGB").save(OUT / f"{key}.png")


def fine(points, n):
    """A smooth line through a few points, evenly spaced."""
    from scipy.interpolate import PchipInterpolator
    points = np.asarray(points, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    return PchipInterpolator(s, points)(np.linspace(0, s[-1], n))


def spin(profile, around, squash=1., shape=None):
    """Turn a line of (radius, height) round the body. The front is in the middle of the texture."""
    a = np.linspace(0, 2 * np.pi, around + 1)
    a[-1] = 0
    r, z = np.repeat(profile[:, :1], around + 1, 1), np.repeat(profile[:, 1:], around + 1, 1)
    if shape:
        r, z = shape(r, z, a[None], np.linspace(0, 1, len(profile))[:, None])
    return np.stack([r * np.sin(a), r * np.cos(a) * squash, z], -1)


def tube(path, radius, around, flat=1., up=Z):
    path, radius = np.asarray(path, float), np.broadcast_to(radius, len(path))
    ahead = np.gradient(path, axis=0)
    for k, d in enumerate(ahead):  # End caps repeat a point or step back. They keep the direction before them.
        size = np.linalg.norm(d)
        ahead[k] = d / size if size > 1e-6 and (not k or d @ ahead[k - 1] > 0) else ahead[k - 1]
    side = np.cross(up, ahead[0])
    side = unit(side if np.linalg.norm(side) > 1e-3 else np.cross(X, ahead[0]))
    a = np.linspace(0, 2 * np.pi, around + 1)
    a[-1] = 0
    rows = []
    for k, (c, d) in enumerate(zip(path, ahead)):
        side = unit(swing(ahead[k - 1], d) @ side) if k else side
        side = unit(side - d * (side @ d))
        rows.append(c + radius[k] * (np.cos(a)[:, None] * side + flat * np.sin(a)[:, None] * np.cross(d, side)))
    return np.array(rows)


def from_line(path):
    path = np.asarray(path, float)
    return lambda c: c - path[((c[:, None] - path[None]) ** 2).sum(2).argmin(1)]


def from_axis(c):
    return c * (1, 1, 0)


def from_point(at):
    return lambda c: c - np.asarray(at)


def box(centre, frame, half, where, weight, taper=1.):
    """frame columns are the directions of the three half sizes. taper narrows the +third end."""
    corner = lambda a, b, c: centre + frame @ (A(a, b, c) * half * ((taper, taper, 1) if c > 0 else (1, 1, 1)))
    for axis in range(3):
        for s in (-1, 1):
            i, j = [k for k in range(3) if k != axis]
            face = np.zeros((2, 2, 3))
            for a in range(2):
                for b in range(2):
                    c = np.zeros(3)
                    c[axis], c[i], c[j] = s, b * 2 - 1, 1 - a * 2
                    face[a, b] = corner(*c)
            add(face, where, weight, from_point(centre))


def blob(centre, frame, half, where, weight, around=8, rows=6):
    a, b = np.linspace(0, 2 * np.pi, around + 1), np.linspace(0, np.pi, rows)
    a[-1] = 0
    p = np.stack([np.sin(b)[:, None] * np.cos(a), np.sin(b)[:, None] * np.sin(a), np.cos(b)[:, None] * np.ones_like(a)], -1)
    add(centre + (p * half) @ frame.T, where, weight, from_point(centre))


def share(rows):
    w = np.zeros((len(rows), len(names)))
    for k, row in enumerate(rows):
        for name, value in row.items():
            w[k, I[name]] += value
    return w


step = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
neck = lambda z: share([{"torso": 1 - t, "head": t} for t in step(z, 2.85, 3.55)])
wrap = lambda a: np.angle(np.exp(1j * (a - np.pi)))  # Angle from the front.
SQUASH = .95

dip = lambda a, w: np.maximum(0, 1 - np.abs(wrap(a)) / w)
HEM = .62  # Below this height the ball is trousers.

# Body: a tumbler toy, a little taller than wide. The collar opens to a point in front.
coat = fine([(.66, 3.05), (.78, 2.93), (1.03, 2.60), (1.27, 2.15), (1.42, 1.62), (1.42, 1.15), (1.24, .66), (.90, .32), (.45, .13), (0, .08)], 17)


def open_collar(r, z, a, v):
    top = np.clip(1 - v / .3, 0, 1) * dip(a, 1.25)
    return r + .05 * top, z - .30 * top


add(spin(coat, 32, SQUASH, open_collar), "coat", "torso", from_axis)
band = np.array([(.60, 3.06), (.71, 3.07), (.735, 3.00), (.80, 2.91)])  # Gold edge of the collar, part of the uniform
add(spin(band, 32, SQUASH, lambda r, z, a, v: (r + (.05 + .03 * v) * dip(a, 1.25), z - .30 * dip(a, 1.25))), "gold", "torso", from_axis)

# Stalk with the face, and over it a natural collar of darker skin that opens in a point in front.
stalk = fine([(.60, 2.7), (.62, 3.1), (.65, 3.5), (.74, 3.85), (.88, 4.30), (1.10, 4.70)], 24)
column = fine([(.60, 2.7), (.62, 3.1), (.65, 3.5), (.74, 3.85), (.88, 4.30), (1.10, 4.70)], 10)
add(spin(column, 32, SQUASH), "stalk", neck(column[:, 1]), from_axis)


def natural_collar(r, z, a, v):
    """From just inside the skin, over a thick rolled edge, down into the coat."""
    edge = 3.56 - .52 * np.maximum(0, 1 - np.abs(wrap(a)) / 1.75) ** 1.7 + .015 * np.sin(5 * a + 1)
    z = edge - np.interp(v, [0, .12, .24, 1], [.05, -.01, .03, 0]) - np.clip((v - .24) / .76, 0, 1) * (edge - 2.62)
    return np.interp(z, stalk[:, 1], stalk[:, 0]) + np.interp(v, [0, .12, .24, .45, 1], [-.03, .075, .125, .075, .045]), z


skin = spin(np.zeros((9, 2)), 32, SQUASH, natural_collar)
add(skin, "veil", neck(skin[..., 2].ravel()), from_axis)

# Cap: puffy lobes of uneven size, parted by creases, and the top a little to one side.
CORE = A(0, 0, 4.35)
k = np.arange(17)
high = np.clip(1 - (k + .5) / 17 * 1.02 + rng.uniform(-.05, .05, 17), 0, 1)
round_ = np.pi * (3 - np.sqrt(5)) * k + rng.uniform(-.28, .28, 17)
LOBES = np.stack([np.sqrt(1 - high ** 2) * np.cos(round_), np.sqrt(1 - high ** 2) * np.sin(round_), high], 1)


def lobes(p):
    """Angle from the nearest crease between two lobes, for points anywhere on the cap."""
    way = p - CORE
    way = way / np.linalg.norm(way, axis=-1, keepdims=True)
    near = np.sort(np.arccos(np.clip(way @ LOBES.T, -1, 1)), -1)
    return near[..., 1] - near[..., 0]


def lumps(r, z, a, v):
    p = np.stack(np.broadcast_arrays(r * np.sin(a), r * np.cos(a), z), -1)
    puff = 1 - np.exp(-(lobes(p) / .20) ** 1.3)
    x, y, h = np.moveaxis(p, -1, 0)
    size = .975 + .075 * puff + .035 * np.sin(2.1 * x + 1) * np.cos(1.7 * y + .5) + .02 * np.sin(3 * a + .4)
    p = CORE + (p - CORE) * (size + .03 * np.sin(1.3 * x + .4) * step(h, 4.6, 5.4))[..., None]
    r, z = np.hypot(p[..., 0], p[..., 1]), p[..., 2]
    room = np.sqrt((r / 1.86) ** 2 + (np.maximum(z - 4.5, 0) / 1.58) ** 2) / .955  # Stay under the glass.
    return r / np.maximum(room, 1), 4.5 + (z - 4.5) / np.where(z > 4.5, np.maximum(room, 1), 1)


cap = fine([(0, 5.86), (.50, 5.85), (.98, 5.68), (1.33, 5.32), (1.52, 4.90), (1.60, 4.60), (1.56, 4.50)], 17)
add(spin(cap, 54, 1, lumps), "cap", "head", from_point((0, 0, 4.7)))
gills = fine([(1.56, 4.50), (1.3, 4.61), (1.02, 4.70)], 4)


def below(r, z, a, v):
    rim_r, rim_z = lumps(np.full_like(r, 1.56), np.full_like(z, 4.50), a, np.ones_like(v))
    return r + (rim_r - 1.56) * (1 - v), z + (rim_z - 4.50) * (1 - v)


add(spin(gills, 54, 1, below), "gills", "head", lambda c: np.tile(-Z, (len(c), 1)))

# Helmet: glass dome, metal rim and two ribs.
TOP, WIDE, TALL, BASE = 6.08, 1.86, 1.58, 4.50
b = np.linspace(0, np.pi / 2, 9)
dome = np.stack([WIDE * np.sin(b) ** .92, BASE + TALL * np.cos(b)], 1)
add(spin(dome, 28), "glass", "head", from_point((0, 0, 4.5)), into="glass")
a = np.linspace(0, 2 * np.pi, 29)
a[-1] = 0
rim = np.stack([WIDE * np.sin(a), WIDE * np.cos(a), np.full(29, BASE)], 1)
add(tube(rim, .085, 6), "metal", "head", from_line(rim))
for s in (-1, 1):
    t = np.linspace(0, np.pi, 15)
    x0, lean = .52, .34  # The rib is where a leaning plane cuts the dome.
    rows = []
    for angle in t:
        lo, hi = 0, 1.
        dy, dz = np.cos(angle), np.sin(angle)
        for _ in range(40):
            k = (lo + hi) / 2
            inside = (x0 + lean * k * dz) ** 2 + (k * dy) ** 2 + (k * dz) ** 2 < 1
            lo, hi = (k, hi) if inside else (lo, k)
        rows.append((s * (x0 + lean * k * dz) * WIDE, -k * dy * WIDE, BASE + k * dz * TALL))
    add(tube(rows, .062, 6), "metal", "head", from_line(rows))


def on_face(x, z, off=0.):
    r = np.interp(z, stalk[:, 1], stalk[:, 0])
    return A(x, -np.sqrt(max(r * r - x * x, 0)) * .94 - off, z)


for s in (-1, 1):
    slope = turn(X, 22) @ turn(Z, s * 18)
    blob(on_face(s * .235, 3.93), slope, A(.082, .05, .145), "black", "head", 8, 6)
    blob(on_face(s * .235 - .025, 3.985, .045), slope, A(.022, .016, .03), "tip", "head", 5, 4)
    line = [on_face(s * x, z, .03) for x, z in ((.13, 4.14), (.23, 4.19), (.34, 4.17))]
    add(tube(line, (.012, .026, .012), 5), "black", "head", from_line(line))
# Tendrils that happen to look like a moustache: fibres of the skin that split and curl up, never quite even.


def tendril(side, points, thick, stretch):
    line = []
    for x, z in points:
        x = x * stretch
        reach = np.interp(z, stalk[:, 1], stalk[:, 0])
        line.append((side * x, -(np.sqrt(.95 ** 2 - x * x) - .95 + reach) * SQUASH - .055 - .10 * x, z))
    line = fine(line, 15)
    t = np.linspace(0, 1, 15)
    add(tube(line, thick * (1 - .72 * t) * (1 + .13 * np.sin(17 * t + side)) * np.r_[np.ones(14), .3], 5), "hair", "head", from_line(line))


for s, stretch, drop in ((-1, 1., 0.), (1, .95, .015)):
    tendril(s, [(-.02, 3.76), (.09, 3.73), (.21, 3.62), (.38, 3.57), (.54, 3.62), (.62, 3.74), (.58, 3.84), (.51, 3.82)], .058, stretch)
    tendril(s, [(.16, 3.66), (.30, 3.54 + drop), (.48, 3.46 + drop), (.66, 3.49), (.77, 3.60), (.76, 3.71), (.69, 3.72)], .050, stretch)
    tendril(s, [(.36, 3.57), (.50, 3.54), (.62, 3.57 - drop), (.70, 3.63)], .032, stretch)

# Wooden pack on the back.
box(A(0, 1.36, 2.28), turn(X, 24), A(.52, .27, .66), "wood", "torso")
for z in (1.95, 2.62):
    box(A(0, 1.36 - .445 * (z - 2.28), z), turn(X, 24), A(.545, .295, .05), "metal", "torso")


def chain_weights(prefix, count, length, end, t):
    """Shares along a limb. Near a joint two bones share."""
    out = []
    for s in np.asarray(t) / length:
        k = int(np.clip(np.floor(s), 0, count - 1))
        f = s - k
        label = lambda i: f"{prefix}{i + 1}" if i < count else end
        if f > .65 and k < count:
            g = .5 * step(f, .65, 1.)
            out.append({label(k): 1 - g, label(k + 1): g})
        elif f < .35 and k > 0:
            g = .5 * (1 - step(f, 0., .35))
            out.append({label(k): 1 - g, label(k - 1): g})
        else:
            out.append({label(k): 1})
    return share(out)


for arm, (side, at) in ARMS.items():
    out = unit(A(side, -.25, 0))
    t = np.r_[-.16, np.linspace(.12, 3.85 * ARM, 13), 3.97 * ARM, 4 * ARM, 4 * ARM]
    r = np.r_[.25, np.linspace(.215, .15, 13), .185, .185, .10]  # Cuff at the end
    path = at + out * t[:, None]
    path[-1] -= out * .02
    add(tube(path, r, 8), "sleeve", chain_weights(arm, 4, ARM, arm + "_hand", np.clip(t, 0, 3.999 * ARM)), from_line(path[:-1]))
    d, s, _ = REST[arm].T
    f = np.radians(np.linspace(0, 285, 11))[:, None]
    wrist = joint[I[arm + "_hand"]]
    hook = np.vstack([wrist - d * .08, wrist + s * HOOK[arm] + HOOK[arm] * (-s * np.cos(f) + d * np.sin(f)) + Z * np.linspace(0, .06, 11)[:, None]])
    add(tube(hook, np.r_[.105, np.linspace(.11, .075, 10), .012], 6), "tip", arm + "_hand", from_line(hook))
for leg, (sx, sy) in LEGS.items():
    out, hip, foot = unit(A(sx, sy * .95, 0)), joint[I[leg + "1"]], joint[I[leg + "_foot"]]
    way = unit(foot - hip)
    t = np.r_[-.1, np.linspace(.1, 3 * LEG, 9), 3 * LEG + .05]
    path = hip + way * t[:, None]
    add(tube(path, np.r_[.30, np.linspace(.30, .205, 9), .15], 8), "trouser", chain_weights(leg, 3, LEG, leg + "_foot", t), from_line(path))
    side = np.cross(Z, out)
    line = fine([foot + Z * .16, foot + Z * .02, foot - Z * .10 + out * .05, foot - Z * .13 + out * .24, foot - Z * .14 + out * .40], 8)
    add(tube(line, (.20, .255, .25, .25, .25, .235, .18, .02), 8, up=side), "boot", leg + "_foot", from_line(line))

# Pistol and grenade in the lower hands.
f, g = REST["ArmLL"], GRIP["ArmLL"]
d, _, up = f.T
across = -np.cross(d, up)
add_model("pistol", pdx_model(*PISTOL), lambda q: g + .95 * ((q[:, :1] + .095) * across - (q[:, 1:2] + .02) * d + (q[:, 2:] + .10) * up), "pistol_node")
add_model("grenade", glb_model(GRENADE), lambda q: GRIP["ArmLR"] + 5.4 * q @ turn(Z, 100).T + Z * .15, "grenade_node")


# --- Paint ------------------------------------------------------------------------------

def noise(shape, size, wrap_x=True):
    return (lambda n: n / np.abs(n).max())(gaussian_filter(rng.normal(size=shape), size, mode=("nearest", "wrap" if wrap_x else "nearest")))


def camouflage(p, scheme, small, seed):
    """Rounded blots like spores and cap spots, in the colours that the vehicles and other soldiers wear."""
    import vehicle_camo as V
    base, patches = V.SCHEMES[scheme]
    c = np.broadcast_to(np.array(base) / 255, p.shape).copy()
    own = np.random.default_rng(seed)
    flat = p.reshape(-1, 3)
    for k, (tone, amount, _) in enumerate(patches):
        if k == 1:  # Broad dark ground below the blots
            value = V.field(p.astype("f4"), seed + 8, 1.5)
            cover = step(value, *(np.quantile(value, 1 - amount) + np.array([-.8, .8])))
        else:
            spread = 60 if k != 3 else 45
            count = int(spread * (.35 if small else 1))
            middles = flat[own.integers(0, len(flat), count)]
            radius = own.uniform(*((.10, .27) if k != 3 else (.04, .09)), count) * (.62 if small else 1)
            away = np.min([np.linalg.norm(p - m, axis=-1) - r_ for m, r_ in zip(middles, radius)], 0)
            away = away + .035 * V.field(p.astype("f4"), seed + k, .45) / 6
            cover = 1 - step(away, -.012, .012)
        c = c + (np.array(tone) / 255 - c) * cover[..., None]
    return c


def paint(cap_colour, scheme=None):
    sheet = np.zeros((SIZE, SIZE, 3))
    sheet[:] = .3

    def region(name):
        x, y, w, h = RECTS[name]
        u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
        p = grids[name]
        at = [v * (p.shape[0] - 1), u * (p.shape[1] - 1)]
        return u, v, np.stack([map_coordinates(p[..., k], at, order=1) for k in range(3)], -1), (h, w)

    def put(name, colour, light=1.):
        x, y, w, h = RECTS[name]
        c = np.broadcast_to(np.asarray(colour, float), (h, w, 3)) * (light[..., None] if np.ndim(light) else light)
        sheet[y:y + h, x:x + w] = np.clip(c, 0, 1)

    mix = lambda a, b, t: a * (1 - t[..., None]) + np.asarray(b, float) * t[..., None]
    line = lambda distance, width: 1 - step(np.abs(distance), width * .5, width)
    GREEN, DARK, GOLD, LEATHER = A(.17, .33, .12), A(.11, .22, .08), A(.72, .55, .10), A(.30, .17, .08)
    if scheme:
        import vehicle_camo as V
        GREEN = np.array(V.SCHEMES[scheme][0]) / 255
        DARK = GREEN * .68

    # Coat
    u, v, p, n = region("coat")
    x, z = p[..., 0], p[..., 2]
    front = p[..., 1] < 0
    cloth = camouflage(p, scheme, False, 5) if scheme else np.broadcast_to(GREEN, n + (3,))
    c = cloth * (1 + .07 * noise(n, 3) + .10 * noise(n, 22))[..., None]
    c = c * (1.06 - .22 * step(-z, -1.9, -.6))[..., None]
    c = mix(c, DARK * .7, .8 * front * line(x, .035))  # Front seam
    for k in range(4):
        c = mix(c, GOLD, front * (1 - step(np.hypot(x - .13, z - (2.35 - .42 * k)), .045, .065)))
    for s_ in (-1, 1):
        px, pz = s_ * .60, 1.98  # Pockets
        dx, dz = np.abs(x - px), z - pz
        inside = front & (dx < .25) & (np.abs(dz) < .27)
        c = c * (1 + .13 * inside)[..., None] if scheme else mix(c, GREEN * 1.28, .9 * inside)
        flap = .10 + .16 * dx / .25
        c = mix(c, DARK * .6, inside * np.maximum.reduce([line(dx - .25, .04), line(np.abs(dz) - .27, .04), line(dz - flap, .035)]))
        c = mix(c, GOLD, front * (1 - step(np.hypot(dx, dz - .06), .03, .05)))
    band = (z - 2.75) - 1.05 * (x - .55)  # Bandolier from the left shoulder to the right hip
    c = mix(c, LEATHER, front * line(band, .19))
    c = mix(c, LEATHER * .5, front * line(np.abs(band) - .15, .03))
    for s_ in (-1, 1):  # Straps of the pack
        c = mix(c, LEATHER, ~front * line(np.abs(x) - .42, .10) * (z > 1.6))
    c = mix(c, (cloth * .82 if scheme else DARK * .95) * (1 + .08 * noise(n, 9))[..., None], step(-z, -HEM - .01, -HEM + .01))
    c = mix(c, DARK * .45, line(z - HEM, .05))
    c = mix(c, DARK * .8, line(z - HEM - .10, .02) * .7)
    put("coat", c)
    # Sleeves and trousers: rings of creases
    for name, base in (("sleeve", GREEN), ("trouser", DARK * 1.15)):
        u, v, p, n = region(name)
        crease = np.sin(2 * np.pi * (v * 11 + .12 * np.sin(2 * np.pi * u) + .25 * noise(n, 14)))
        if scheme:
            base = camouflage(p, scheme, True, 11 if name == "sleeve" else 23) * (1 if name == "sleeve" else .82)
        put(name, base, 1 + (.07 if scheme else .13) * crease + .06 * noise(n, 2))
        if name == "sleeve":
            x_, y_, w_, h_ = RECTS[name]
            sheet[y_ + int(h_ * .89):y_ + h_, x_:x_ + w_] = GOLD * .95
    u, v, p, n = region("boot")
    put("boot", A(.16, .10, .06), 1 + .15 * noise(n, 4) - .35 * step(np.abs(p[..., 2] - p[..., 2].min()), .09, .02))
    # Cap: spots and wrinkles set in space, so they do not smear.
    base = np.asarray(cap_colour, float)
    u, v, p, n = region("cap")
    way = p - A(0, 0, 4.4)
    way /= np.linalg.norm(way, axis=-1, keepdims=True)
    c = np.broadcast_to(base, n + (3,)) * (1 + .10 * noise(n, 10))[..., None]
    c = c * (1.12 - .25 * v[..., None])
    wobble = .13 * noise(n, 9) + .06 * noise(n, 3.5)
    golden = np.pi * (3 - np.sqrt(5))
    for k in range(22):
        h = 1 - (k + .5) / 22 * .93
        spot = A(np.sqrt(1 - h * h) * np.cos(golden * k), np.sqrt(1 - h * h) * np.sin(golden * k), h)
        c = mix(c, base * .58, 1 - step(np.arccos(np.clip(way @ spot, -1, 1)) + wobble, .12 + .035 * (k % 3), .15 + .035 * (k % 3)))
    split = lobes(p + .05 * noise(n, 6)[..., None])  # Dark creases that fade in and out
    c = mix(c, base * .30, (1 - step(split, .012, .045)) * step(noise(n, 20), -.05, .30) * .75)
    c = c * (.92 + .11 * step(split, 0, .30))[..., None]
    c = mix(c, (.93, .92, .88), step(v + .02 * noise(n, 6), .945, .96))
    put("cap", c)
    u, v, p, n = region("gills")
    put("gills", base * .82, .72 + .28 * np.cos(2 * np.pi * 56 * u))
    # Stalk and veil: pale with grey fibres
    PALE = A(.90, .89, .85)
    for name in ("stalk", "veil"):
        u, v, p, n = region(name)
        fibre = np.repeat(noise((1, n[1]), (0, 2.2)), n[0], 0)
        light = 1 - (.14 if name == "stalk" else .24) * np.clip(fibre * 1.6, 0, 1) + .02 * noise(n, 5)
        put(name, PALE if name == "stalk" else PALE * .76, light)
    u, v, p, n = region("tip")
    put("tip", PALE * 1.04, 1 + .03 * noise(n, 6))
    for name, colour, rough in (("metal", (.56, .58, .58), .10), ("gold", GOLD, .08), ("hair", (.55, .54, .515), .22), ("black", (.015, .015, .02), 0)):
        h, w = RECTS[name][3], RECTS[name][2]
        put(name, A(*colour), 1 + rough * noise((h, w), (1, 5) if name == "hair" else 3))
    u, v, p, n = region("wood")
    plank = line(np.mod(u * 4, 1) - .5, .06)
    grain = noise(n, (16, 1.2))
    put("wood", A(.38, .19, .08), 1 + .22 * grain - .5 * plank)
    return Image.fromarray((np.clip(sheet, 0, 1) * 255).astype("u1"))


def paint_glass():
    h, w = 256, 512
    u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
    c = np.zeros((h, w, 4))
    glow = .5 + .5 * np.cos(2 * np.pi * (u - .42))  # Sheen from one side
    c[..., :3] = A(.30, .66, .58) + (A(.72, .95, .86) - A(.30, .66, .58)) * (.55 * glow * step(-v, -.55, -.1))[..., None]
    c[..., 3] = .30 + .20 * step(v, .72, 1) + .10 * glow * step(-v, -.5, -.1)
    return Image.fromarray((np.clip(c, 0, 1) * 255).astype("u1"))


# --- Poses ------------------------------------------------------------------------------

miss = []


def curve(start, leave, end, arrive, count, length):
    """Joints of a limb: a curve that leaves the body and reaches its target in the given directions, as long as the limb."""
    total = count * length

    def bend(k):
        t = np.linspace(0, 1, 60)[:, None]
        return (1 - t) ** 3 * start + 3 * (1 - t) ** 2 * t * (start + leave * k) + 3 * (1 - t) * t * t * (end - arrive * k) + t ** 3 * end
    size = lambda c: np.linalg.norm(np.diff(c, axis=0), axis=1).sum()
    lo, hi = 0., 3 * total
    for _ in range(40):
        k = (lo + hi) / 2
        lo, hi = (k, hi) if size(bend(k)) < total else (lo, k)
    c = bend(lo)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    p = np.stack([np.interp(np.linspace(0, s[-1], count + 1), s, c[:, k]) for k in range(3)], 1)
    for _ in range(60):  # Exact bone lengths, both ends held.
        p[-1] = end
        for i in range(count - 1, -1, -1):
            p[i] = p[i + 1] + unit(p[i] - p[i + 1]) * length
        p[0] = start
        for i in range(count):
            p[i + 1] = p[i] + unit(p[i + 1] - p[i]) * length
    miss.append(np.linalg.norm(p[-1] - end))
    return p


def blend(a, b, t):
    """Turn a on its way to turn b."""
    from scipy.spatial.transform import Rotation
    return turn_vector(t * Rotation.from_matrix(b @ a.T).as_rotvec()) @ a


def turn_vector(v):
    angle = np.linalg.norm(v)
    return np.eye(3) if angle < 1e-9 else turn(v, np.degrees(angle))


def solve(pose):
    """World matrix of every bone from body turns, hand holds (grip point, arm direction, axis) and feet."""
    m, q = {"root": np.eye(3)}, {"root": A(0, 0, 0)}
    m["torso"], q["torso"] = pose["torso"], joint[1] + pose["shift"] + Z * LIFT
    # Clips that lean forward hold the head further back, or the cap covers the eyes.
    m["head"] = m["torso"] @ pose["head"] @ turn(X, -pose.get("back", HEAD_BACK))
    at = lambda b, x, up: q[up] + m[up] @ (x - joint[I[up]])
    q["head"] = at("head", joint[2], "torso")

    def limb(prefix, count, points, rest):
        turned = m["torso"]
        for k in range(count):
            b = f"{prefix}{k + 1}"
            turned = swing(turned @ rest, points[k + 1] - points[k]) @ turned
            m[b], q[b] = turned, points[k]
    for arm, (side, shoulder) in ARMS.items():
        grip, along, axis, leave = pose[arm]
        grip = grip + Z * LIFT
        frame = hand_frame(side, along, axis)
        wrist = grip - frame[:, 1] * HOOK[arm]
        points = curve(at("", shoulder, "torso"), m["torso"] @ unit(leave), wrist, frame[:, 0], 4, ARM)
        limb(arm, 4, points, unit(A(side, -.25, 0)))
        m[arm + "_hand"], q[arm + "_hand"] = frame @ REST[arm].T, points[-1]
    ahead, up = unit(pose["aim"]), pose.get("top", Z)
    up = unit(up - ahead * (up @ ahead))
    m["Right_Hand_node"] = np.stack([np.cross(-ahead, up), -ahead, up], 1)
    q["Right_Hand_node"] = pose["ArmUR"][0] + Z * LIFT
    for node in ("pistol_node", "grenade_node"):
        hand = HELD[node] + "_hand"
        m[node], q[node] = m[hand], at(node, joint[I[node]], hand)
    for node, (place, own, share_) in pose.get("down", {}).items():  # Lying on the ground, or on its way there
        m[node], q[node] = blend(m[node], own, share_), q[node] + (place - q[node]) * share_
    for leg, (sx, sy) in LEGS.items():
        out, hip, foot = unit(A(sx, sy * .95, 0)), joint[I[leg + "1"]], joint[I[leg + "_foot"]]
        target, pitch = pose[leg]
        points = curve(at("", hip, "torso"), unit(.75 * out - Z), target, unit(-Z - .1 * out), 3, LEG)
        limb(leg, 3, points, unit(foot - hip))
        m[leg + "_foot"], q[leg + "_foot"] = pitch if np.ndim(pitch) else turn(X, pitch), points[-1]
    out = np.tile(np.eye(4), (len(names), 1, 1))
    for n_, i in I.items():
        out[i, :3, :3], out[i, :3, 3] = m[n_], q[n_]
    return out


LIFT = .38  # The coat hangs this much higher than it was modelled, to show the legs.
SOLE = .385  # Height of the ankle joint above the ground.
wave = lambda t, cycles=1, phase=0.: np.sin(2 * np.pi * (cycles * t + phase))


def feet(t=0., stride=0., lift=0.):
    out = {}
    for leg, (sx, sy) in LEGS.items():
        u = (t + (0 if sx * sy > 0 else .5)) % 1  # Diagonal pairs step together.
        ground = u < .55
        y = (-1 + 2 * u / .55) if ground else np.cos(np.pi * (u - .55) / .45)
        rise = 0 if ground else np.sin(np.pi * (u - .55) / .45)
        out[leg] = (A(sx * 1.17, sy * 1.10 + stride * y, SOLE + lift * rise), -22 * rise * bool(lift))
    return out


def rifle(grip, aim, ahead, top=Z):
    """Both upper hands on one rifle. ahead: how far along the barrel the left hand holds it."""
    aim = unit(aim)
    up = unit(top - aim * (top @ aim))
    return {"ArmUR": (grip, aim + .2 * X, up, A(-1, -.3, -.5)), "ArmUL": (grip + aim * ahead + up * .13, A(-1, 0, .25), aim, A(1, -.6, -.3)), "aim": aim, "top": top}


def lying():
    """Places and turns of the rifle, pistol and grenade on the ground beside him."""
    from species_infantry import read, surfaces
    gun = next(m[1] for _, m in surfaces(read((UNITS / "weapons/lok_m16.mesh").read_bytes())))["p"].reshape(-1, 3)[:, [0, 2, 1]] * RIFLE
    side = np.stack([-Z, Y, X], 1)  # The rifle on its left side, the barrel ahead
    d = REST["ArmLL"][:, 0]
    pistol = np.stack([-Y, X, np.cross(-Y, X)], 1) @ np.stack([d, Z, np.cross(d, Z)], 1).T
    out = {}
    for node, own, points, (x, y) in (("Right_Hand_node", side, gun, (-2.75, .5)), ("pistol_node", pistol, parts["pistol"][0][0] - joint[I["pistol_node"]], (2.45, -.7)),
                                      ("grenade_node", np.eye(3), parts["grenade"][0][0] - joint[I["grenade_node"]], (2.55, .3))):
        out[node] = A(x, y, .02 - (points @ own.T)[:, 2].min()), own
    return out


DOWN = lying()
smooth = lambda t, a, b: step(t, a, b)


def firing(t, kicks, snaps):
    """Both upper hands on the rifle at the shoulder, pistol ahead, grenade ready. kicks and snaps: frames of the shots."""
    frame = t * 60
    back = sum(np.exp(-(frame - s) / 2.5) * (frame >= s) for s in kicks)
    snap = sum(np.exp(-(frame - s) / 3.7) * (frame >= s) for s in snaps)
    pose = dict(back=HEAD_BACK + 7, shift=A(0, -.12 + .06 * back, -.10 + .01 * wave(t)), torso=turn(Z, -14) @ turn(X, 5 - 2.2 * back), head=turn(Z, 13) @ turn(X, -2 + 3 * back)) | feet()
    pose |= rifle(A(-1.08, -1.02 + .13 * back, 3.02 + .02 * back), A(.05, -1, .02 + .03 * back), .98)
    pose["ArmLL"] = (A(1.62, -1.90 + .22 * snap, 2.35 + .12 * snap), A(-.05, -1, .02 + .35 * snap), A(0, 0, 1), A(1, -.4, -.4))
    pose["ArmLR"] = (A(-2.15, .30, 1.80 + .06 * wave(t, 2)), A(-.4, .8, .3), A(-.35, .1, 1), A(-1, .2, -.4))
    return pose


def pushup(t):
    """Two push-ups on four fists. The lower two feet hold the ground, the upper two dangle."""
    low = .5 + .5 * np.cos(2 * np.pi * (2 * t + .5))
    low = low ** .85
    rise = 30 - 23 * low
    body = turn(X, 90 - rise)
    pivot = A(0, 1.45, 1.98 - .42 * low)
    pose = dict(shift=pivot - joint[1] - Z * LIFT, torso=body, head=turn(X, -24 - 5 * low) @ turn(Y, 3 * wave(t)))
    for arm, x, y in (("ArmUR", -1.42, -.35), ("ArmUL", 1.42, -.35), ("ArmLR", -1.62, .75), ("ArmLL", 1.62, .75)):
        side = np.sign(x)
        pose[arm] = (A(x, y, HOOK[arm] + .10 - LIFT), A(-side * .12, .1, -1), Y, A(side, -.1, .25))
    for leg, (sx, sy) in LEGS.items():
        if sy < 0:
            pose[leg] = (A(sx * 1.0, 2.62, .52), 62)
        else:
            swing_ = .10 * wave(t, 2, .15 + .12 * sx)
            pose[leg] = (pivot + body @ A(sx * .85, .95 + swing_, -1.42), 90 - rise + 12 + 60 * swing_)
    pose |= {"aim": -Y, "down": {node: (*place, 1.) for node, place in DOWN.items()}}
    return pose


def dying(t, limp=None):
    """Hit, he rocks like a tumbler toy, then keels over on his back with his feet in the air and drops everything."""
    rock = 15 * np.sin(np.pi * smooth(t, 0, .30)) - 6 * np.sin(np.pi * smooth(t, .22, .46))
    fall = smooth(t, .34, .70)
    after = smooth(t, .66, .76) * (1 - smooth(t, .76, .98)) * np.sin((t - .66) * 34) * 6
    tilt = rock + 92 * fall ** 1.5 + after
    limp = 0. if limp is None else limp
    body = turn(Z, 10 * fall) @ turn(X, -tilt)
    shift = A(0, 1.15 * np.radians(tilt), 0)
    pivot = joint[1] + shift + Z * LIFT
    pose = dict(shift=shift, torso=body, head=turn(X, 10 * np.sin(np.pi * smooth(t, .05, .35)) + 14 * fall) @ turn(Y, 9 * fall))
    start = pose_at("idle", 0)
    for arm, (side, _) in ARMS.items():
        grip, along, axis, leave = start[arm]
        upper = arm[3] == "U"
        rest = pivot + body @ (A(side * (2.0 if upper else 2.35), -.25 if upper else -.5, 2.75 if upper else 1.35) - joint[1]) - Z * LIFT
        pose[arm] = (grip + (rest - grip) * limp, unit(along) * (1 - limp) + body @ unit(A(side, -.2, .2)) * limp, unit(axis) * (1 - limp) + body @ unit(A(-.2 * side, -1, .15)) * limp, leave)
    stand = feet()
    for leg, (sx, sy) in LEGS.items():
        up = pivot + body @ (A(sx * 1.05, sy * .85 - .35, .10) - joint[1])
        loose = limp
        pose[leg] = (stand[leg][0] * (1 - loose) + up * loose, blend(np.eye(3), body, loose))
    pose |= {"aim": start["aim"], "top": start["top"]}
    return pose


def fallen(t, let_go=.30):
    """The death pose. Each joint turns from its standing to its limp angle, so no hand is dragged through the body."""
    now, still, limp = solve(dying(t)), solve(pose_at("idle", 0)), solve(dying(1., 1.))
    planted = solve(dying(min(t, let_go)))  # Later the feet are off the ground.
    own = lambda m, i: m[parent[i], :3, :3].T @ m[i, :3, :3]
    out = now.copy()
    for i, n in enumerate(names):
        if n[:3] in ("Arm", "Leg"):
            arm = n[:3] == "Arm"
            late = .02 * list(ARMS if arm else LEGS).index(n[:5])
            share_ = smooth(t, .26 + late, .74 + late)
            up = parent[i]
            wobble = turn(X, 7 * np.sin(24 * t + i) * smooth(t, .62, .74) * (1 - smooth(t, .76, .97))) if n[5:] == "2" else np.eye(3)
            out[i, :3, :3] = out[up, :3, :3] @ blend(own(still if arm else planted, i), own(limp, i), share_) @ wobble
            out[i, :3, 3] = out[up, :3, 3] + out[up, :3, :3] @ (joint[i] - joint[up])
    drop = smooth(t, let_go, let_go + .28)
    before = fallen(let_go) if t > let_go else None
    for node, arm in HELD.items():
        i, hand = I[node], I[arm + "_hand"]
        if before is None:  # Still in the hand
            grip = still[hand, :3, :3].T
            out[i, :3, :3] = out[hand, :3, :3] @ grip @ still[i, :3, :3]
            out[i, :3, 3] = out[hand, :3, 3] + out[hand, :3, :3] @ grip @ (still[i, :3, 3] - still[hand, :3, 3])
        else:
            place, lie = DOWN[node]
            out[i, :3, :3], out[i, :3, 3] = blend(before[i, :3, :3], lie, drop), before[i, :3, 3] + (place - before[i, :3, 3]) * drop
    return out


def pose_at(clip, t):
    if clip == "attack":
        return firing(t, (9, 15, 21), (35, 45))
    if clip == "charge":  # The muzzle flash comes half a second in.
        pose = firing(t, (15, 20, 25, 45, 50), (4, 34))
        bob = A(0, 0, .055 * wave(t, 4, .1))
        pose["shift"] = pose["shift"] + bob + A(0, -.08, 0)
        pose["torso"] = pose["torso"] @ turn(Y, 2.5 * wave(t, 2)) @ turn(X, 3)
        for arm in ARMS:
            pose[arm] = (pose[arm][0] + .7 * bob, *pose[arm][1:])
        return pose | feet(2 * t, .34, .28) | {"back": HEAD_BACK + 11}
    if clip == "training":
        return pushup(t)
    if clip == "retreat":  # A scurry, with the loose arms up
        pose = dict(back=HEAD_BACK + 10, shift=A(0, -.10, -.08 + .07 * wave(t, 2, .1)), torso=turn(X, 13) @ turn(Y, 4 * wave(t)) @ turn(Z, 6 * wave(t)), head=turn(X, -7 + 4 * wave(t, 2, -.1)) @ turn(Y, -4 * wave(t))) | feet(t, .36, .27)
        bob = A(0, 0, .07 * wave(t, 2))
        pose |= rifle(A(-.62, -1.82, 2.10) + bob, A(.72, -.22, .55), 1.0, A(-.55, -.25, .72))
        pose["ArmLL"] = (A(2.10, -.75 + .25 * wave(t), 2.55 + .10 * wave(t, 2, .2)), A(.12, -.35, .9), A(.1, .9, .35), A(1, 0, -.6))
        pose["ArmLR"] = (A(-2.15, -.65 - .25 * wave(t), 1.75 + .10 * wave(t, 2, .3)), A(-.1, -1, .3), A(-.15, 0, 1), A(-1, .1, -.5))
        return pose
    if clip == "move":
        pose = dict(back=HEAD_BACK + 4, shift=A(0, -.02, -.10 + .06 * wave(t, 2, .1)), torso=turn(X, 7) @ turn(Y, 2.5 * wave(t)) @ turn(Z, 4 * wave(t)), head=turn(X, -5 + 2.5 * wave(t, 2, -.1)) @ turn(Y, -2 * wave(t))) | feet(t, .36, .30)
        bob = A(0, 0, .05 * wave(t, 2))
        swing_ = .22 * wave(t)
    else:
        pose = dict(shift=A(0, 0, .035 * wave(t, 2)), torso=turn(Z, 1.5 * wave(t)), head=turn(Z, 10 * wave(t)) @ turn(X, 1.2 * wave(t, 2, -.15))) | feet()
        bob = A(0, 0, .03 * wave(t, 2, -.1))
        swing_ = 0
    pose |= rifle(A(-.62, -1.66, 2.10) + bob, A(.72, -.22, .55), 1.0, A(-.55, -.25, .72))
    pose["ArmLL"] = (A(2.15, -1.0 + swing_, 2.30 + .05 * wave(t, 2, .2)), A(.12, -.45, .85), A(.1, .85, .45), A(1, 0, -.6))
    pose["ArmLR"] = (A(-2.15, -.80 - swing_, 1.42 + .05 * wave(t, 2, .3)), A(-.1, -1, .1), A(-.15, 0, 1), A(-1, .1, -.5))
    return pose


def fit_head(v, w, where):
    """Tilts the cap and helmet, and enlarges and raises the face. The paint still uses the shapes from before."""
    if (w[:, I["head"]] < .9).all():
        return v
    v = v.copy()
    if where in ("black", "tip", "hair"):
        out = lambda x, z: np.sqrt(np.maximum(np.interp(z, stalk[:, 1], stalk[:, 0]) ** 2 - x * x, .01)) * SQUASH
        x, z = v[:, 0] * FACE_SIZE, 3.80 + FACE_UP + (v[:, 2] - 3.80) * FACE_SIZE
        v[:, 1] += out(v[:, 0], v[:, 2]) - out(x, z)
        v[:, 0], v[:, 2] = x, z
    share_ = np.ones(len(v)) if where in ("cap", "gills", "metal", "glass") else step(v[:, 2], 4.15, 4.65) if where in ("stalk", "black", "tip", "hair") else np.zeros(len(v))
    for k in np.flatnonzero(share_):
        v[k] = CAP_AT + turn(X, -CAP_BACK * share_[k]) @ (v[k] - CAP_AT) * (1 + (CAP_SIZE - 1) * share_[k])
    return v


CAP_AT = A(0, 0, 4.55)
for pieces in parts.values():
    pieces[:] = [(fit_head(v, w, where), f, uv, w, where) for v, f, uv, w, where in pieces]

# --- Build ------------------------------------------------------------------------------

(OUT / "frames").mkdir(parents=True, exist_ok=True)
data = dict(names=names, parent=parent, joint=np.array(joint))
for key, pieces in parts.items():
    base = np.cumsum([0] + [len(v) for v, *_ in pieces])
    w = np.vstack([p[3] for p in pieces])
    assert np.allclose(w.sum(1), 1) and (w > 0).sum(1).max() <= 4
    data |= {key + "_v": np.vstack([p[0] for p in pieces]), key + "_f": np.vstack([p[1] + b for p, b in zip(pieces, base)]), key + "_uv": np.vstack([p[2] for p in pieces]), key + "_w": w}
    print(key, len(data[key + "_v"]), "points,", len(data[key + "_f"]), "triangles")
assert len(names) <= 50
print(len(names), "bones")
for clip, count in CLIPS.items():
    miss.clear()
    data["pose_" + clip] = np.array([fallen(f / (count - 1)) if clip == "death" else solve(pose_at(clip, f / count)) for f in range(count)])
    poses = data["pose_" + clip]
    spots = np.c_[data["body_v"], np.ones(len(data["body_v"]))]
    low = []
    miss[:] = [0] if clip == "death" else miss  # Not made of targets
    for m in poses:
        if clip == "death":  # Rolling, whatever is lowest lies on the ground.
            shift = m.copy()
            shift[:, :3, 3] -= np.einsum("bij,bj->bi", m[:, :3, :3], np.array(joint))
            m[[i for i, n in enumerate(names) if n not in HELD], 2, 3] += .02 - np.einsum("vb,bij,vj->vi", data["body_w"], shift, spots)[:, 2].min()
        shift = m.copy()
        shift[:, :3, 3] -= np.einsum("bij,bj->bi", m[:, :3, :3], np.array(joint))
        low.append(np.einsum("vb,bij,vj->vi", data["body_w"], shift, spots)[:, 2].min())
    jump = np.abs(np.roll(poses, -1, 0) - poses)[:, :, :3, :3].max((1, 2, 3))
    print(f"{clip}: target miss {max(miss):.3f}, lowest point {min(low):.3f} to {max(low):.3f}, largest turn between frames {jump.max():.2f}, at the seam {jump[-1]:.2f}")
np.savez(OUT / "model.npz", **data)
blender = os.getenv("BLENDER_EXE", "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe")


def run(*jobs):
    logs = [open(OUT / f"{job}.log", "w+") for job in jobs]
    work = [subprocess.Popen([blender, "-b", "--python-exit-code", "1", "-P", __file__, "--", job, *sys.argv[1:]], stdout=log, stderr=subprocess.STDOUT) for job, log in zip(jobs, logs)]
    for job, log, process in zip(jobs, logs, work):
        if process.wait():
            log.seek(0)
            print(job, "failed:", log.read()[-2500:])
        log.close()
    return any(process.returncode for process in work)


from concurrent.futures import ThreadPoolExecutor

clips_only = "--clips" in sys.argv and (OUT / "shade.npy").exists()
baking = ThreadPoolExecutor(1).submit(lambda: False if clips_only else run("bake"))  # Runs while the textures are painted
state = rng.bit_generator.state
camo, install = "--camo" in sys.argv, "--install" in sys.argv
INSTALLED = {"red_woodland": "", "red_desert": "_desert", "red_tundra": "_snow"}  # The game swaps the texture by climate.
LOOKS = {"red": (CAPS["red"], None)} | {f"red_{scheme}": (CAPS["red"], scheme) for scheme in CAMO} if camo else {look: (CAPS["red"], look[4:]) for look in INSTALLED} if install else {cap: (colour, None) for cap, colour in CAPS.items()}


def paint_look(cap_name):
    rng.bit_generator.state = state
    paint(*LOOKS[cap_name]).save(OUT / f"paint_{cap_name}.png")
for cap_name in LOOKS:
    paint_look(cap_name)
paint_glass().save(OUT / "puffian_glass.png")
if baking.result():
    sys.exit("The shading failed.")
shade = gaussian_filter(np.load(OUT / "shade.npy"), 2)
least = np.full((SIZE, SIZE), .30)
for where, value in (("coat", .62), ("tip", .85), ("trouser", .72), ("hair", .75), ("metal", .75)):  # Shared by several limbs or covered in the rest pose only
    x, y, w, h = RECTS[where]
    least[y:y + h, x:x + w] = value
for cap_name in LOOKS:
    skin = np.asarray(Image.open(OUT / f"paint_{cap_name}.png"), float)
    skin = skin * (least + (1 - least) * np.clip(shade, 0, 1))[..., None]
    Image.fromarray(skin.astype("u1")).save(OUT / f"puffian_{cap_name}.png")
if camo:
    if run(*(f"camo_{c}" for c in ("plain", *CAMO))):
        sys.exit("A render failed.")

    def label(sheet, columns, rows, cell, left):
        pen = ImageDraw.Draw(sheet)
        for k, text in enumerate(columns):
            pen.text((left + k * cell[0] + cell[0] / 2, 22), text, fill="white", font_size=24, anchor="mm")
        for k, text in enumerate(rows):
            tile = Image.new("RGB", (cell[1], left), (38, 40, 38))
            ImageDraw.Draw(tile).text((cell[1] / 2, left / 2), text, fill="white", font_size=24, anchor="mm")
            sheet.paste(tile.rotate(90, expand=True), (0, 44 + k * cell[1]))
        return sheet

    def board(columns, rows, cell, picture, name):
        sheet = Image.new("RGB", (44 + cell[0] * len(columns), 44 + cell[1] * len(rows)), (38, 40, 38))
        for x in range(len(columns)):
            for y in range(len(rows)):
                sheet.paste(Image.open(OUT / "frames" / picture(x, y)).convert("RGB"), (44 + x * cell[0], 44 + y * cell[1]))
        label(sheet, columns, rows, cell, 44).save(OUT / name)
    colours = ["plain", *CAMO]
    board(["Plain green", "Woodland", "Desert", "Snow", "Grey"], ["Front", "Back", "Firing", "From above"], (400, 440), lambda x, y: f"camo_{colours[x]}_{y}.png", "camo.png")
    titles, sides = list(SCENES), ["Woodland", "Desert", "Snow", "Grey"]
    board(titles[:4], sides, (520, 400), lambda x, y: f"scene_{CAMO[y]}_{x}.png", "camo_vehicles.png")
    board(titles[4:], sides, (520, 400), lambda x, y: f"scene_{CAMO[y]}_{x + 4}.png", "camo_guns.png")
    print("Wrote", OUT)
    sys.exit()
def moving():
    """All clips side by side at their real speed, and six steps of each."""
    frames, size = OUT / "frames", 380
    clip_picture = lambda c, k: Image.open(frames / f"{c}_{k % ((CLIPS[c] + 1) // 2) * 2:03}.png").convert("RGB")
    pages = []
    for k in range(120):
        page = Image.new("RGB", (size * 4, (size + 26) * 2), (38, 40, 38))
        for n, (c, count) in enumerate(CLIPS.items()):
            x, y = n % 4 * size, n // 4 * (size + 26)
            page.paste(clip_picture(c, min(k % 60, count // 2 - 1) if c == "death" else k), (x, y + 26))
            ImageDraw.Draw(page).text((x + size / 2, y + 13), {"attack": "defend (standing)", "charge": "attack (advancing)"}.get(c, c), fill="white", font_size=18, anchor="mm")
        pages.append(page.resize((size * 5 // 2, (size + 26) * 5 // 4)).quantize(48, dither=Image.Dither.NONE))
    pages[0].save(OUT / "clips.gif", save_all=True, append_images=pages[1:], duration=67, loop=0)
    steps = Image.new("RGB", (size * 6, size * len(CLIPS)))
    for n, (c, count) in enumerate(CLIPS.items()):
        for k in range(6):
            steps.paste(clip_picture(c, k * (count // 2 - 1) // (5 if c == "death" else 6)), (k * size, n * size))
    steps.resize((size * 4, size * len(CLIPS) * 2 // 3)).save(OUT / "steps.png")


def export():
    """The mesh, clips, textures and entity files of the game. Game space is x, z, y of ours."""
    import species_infantry as G
    folder = UNITS / "infantry_puffian"
    folder.mkdir(exist_ok=True)
    swap = np.eye(3)[[0, 2, 1]]
    at = np.array(joint) @ swap
    bones = [[n, {"ix": np.array([i], "i4")} | ({"pa": np.array([parent[i]], "i4")} if parent[i] >= 0 else {}) | {"tx": np.r_[np.eye(3).ravel(), -at[i]].astype("f4")}, []] for i, n in enumerate(names)]
    shapes = []
    # The glass comes last, so it is blended over the cap.
    for key, shader, diffuse, gloss in (("body", "PdxMeshAdvanced", "lok_puffian_infantry_diffuse.dds", "lok_axolin_matte.dds"), ("pistol", "PdxMeshAdvanced", PISTOL[1].name, "lok_axolin_matte.dds"),
                                        ("grenade", "PdxMeshAdvanced", "lok_puffian_grenade.dds", "lok_axolin_matte.dds"), ("glass", "PdxMeshLokGlass", "lok_puffian_glass.dds", "lok_puffian_glass_specular.dds")):
        v, f, uv, w = data[key + "_v"], data[key + "_f"], data[key + "_uv"], data[key + "_w"]
        across = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])  # Longer for bigger triangles
        n = np.zeros_like(v)
        for k in range(3):
            np.add.at(n, f[:, k], across)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        corner = np.c_[f.ravel(), (uv.reshape(-1, 2) * 1e5).round()].astype(int)
        _, first, new = np.unique(corner, axis=0, return_index=True, return_inverse=True)
        point, uv = f.ravel()[first], uv.reshape(-1, 2)[first] * (1, -1) + (0, 1)
        tri = new.ravel().reshape(-1, 3)[:, ::-1]
        p, n, w = v[point] @ swap, n[point] @ swap, w[point]
        e1, e2 = p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]
        d1, d2 = uv[tri[:, 1]] - uv[tri[:, 0]], uv[tri[:, 2]] - uv[tri[:, 0]]
        size = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
        along = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * np.sign(size)[:, None]
        ta = np.zeros_like(p)
        for k in range(3):
            np.add.at(ta, tri[:, k], along)
        ta -= n * (ta * n).sum(1, keepdims=True)
        weak = np.linalg.norm(ta, axis=1) < 1e-6
        axis = np.eye(3)[np.abs(n[weak]).argmin(1)]
        ta[weak] = axis - n[weak] * (axis * n[weak]).sum(1, keepdims=True)
        ta /= np.linalg.norm(ta, axis=1, keepdims=True)
        best = np.argsort(-w, 1)[:, :4]
        share_ = np.take_along_axis(w, best, 1)
        share_[share_ < .01] = 0
        share_ /= share_.sum(1, keepdims=True)
        middle = (p.min(0) + p.max(0)) / 2
        flat = lambda a: np.asarray(a).astype("f4").ravel()
        mesh = ["mesh", {"p": flat(p), "n": flat(n), "ta": flat(np.c_[ta, np.ones(len(ta))]), "u0": flat(uv), "tri": tri.astype("i4").ravel(), "boundingsphere": flat([*middle, np.linalg.norm(p - middle, axis=1).max()])},
                [["aabb", {"min": flat(p.min(0)), "max": flat(p.max(0))}, []],
                 ["material", {"shader": [shader], "diff": [diffuse], "n": [G.FLAT], "spec": [gloss]}, []],
                 ["skin", {"bones": np.array([4], "i4"), "ix": np.where(share_ > 0, best, -1).astype("i4").ravel(), "w": flat(share_)}, []]]]
        shapes.append([f"puffian_{key}", {}, [mesh, ["skeleton", {}, bones]]])
        print(key, len(p), "corners,", len(tri), "triangles")
    (folder / "lok_infantry_puffian.mesh").write_bytes(G.write(["", {"pdxasset": np.array([1, 0], "i4")}, [["object", {}, shapes], ["locator", {}, []]]]))

    for old in folder.glob("*.anim"):
        old.unlink()
    ids, rows = {"attack": "attack", "charge": "charge_mg_shoot"}, []
    for name, count in CLIPS.items():
        poses = data["pose_" + name]
        if name != "death":
            poses = np.concatenate([poses, poses[:1]])  # The last frame of a loop is the first again.
        turns, places = swap @ poses[:, :, :3, :3] @ swap, poses[:, :, :3, 3] @ swap
        for place, aside in (("", 0), ("transport_", BESIDE)):
            tracks = []
            for i, bone_ in enumerate(names):
                if parent[i] < 0:
                    t, m = places[:, i] + (aside, 0, 0), turns[:, i]
                else:
                    back = turns[:, parent[i]].transpose(0, 2, 1)
                    t, m = np.einsum("fij,fj->fi", back, places[:, i] - places[:, parent[i]]), back @ turns[:, i]
                q = np.array([G.quaternion(x) for x in m])
                q[0] *= -1 if q[0, 3] < 0 else 1
                for k in range(1, len(q)):
                    q[k] *= -1 if q[k] @ q[k - 1] < 0 else 1
                tracks.append((bone_, t, q, RIFLE if bone_ == "Right_Hand_node" else 1.))
            key = f"lok_infantry_puffian_{place}{ids.get(name, name)}"
            (folder / f"{key}.anim").write_bytes(G.clip_file(tracks, len(poses)))
            rows.append(f'animation = {{ name = "{key}" file = "{key}.anim" }}\r\n')
    (folder / "lok_infantry_puffian.asset").write_bytes("".join(rows).encode())

    for look, climate in INSTALLED.items():
        subprocess.run(["magick", str(OUT / f"puffian_{look}.png"), "-alpha", "off", "-define", "dds:compression=dxt1", "-define", "dds:mipmaps=9", str(folder / f"lok_puffian_infantry_diffuse{climate}.dds")], check=True)
    subprocess.run(["magick", str(OUT / "grenade.png"), "-alpha", "off", "-define", "dds:compression=dxt1", "-define", "dds:mipmaps=4", str(folder / "lok_puffian_grenade.dds")], check=True)
    subprocess.run(["magick", str(OUT / "puffian_glass.png"), "-define", "dds:compression=dxt5", "-define", "dds:mipmaps=7", str(folder / "lok_puffian_glass.dds")], check=True)
    Image.new("RGBA", (16, 16), (0, 170, 0, 205)).save(OUT / "gloss.png")
    subprocess.run(["magick", str(OUT / "gloss.png"), "-define", "dds:compression=none", "-define", "dds:mipmaps=0", str(folder / "lok_puffian_glass_specular.dds")], check=True)

    entities = ROOT / "gfx/entities"
    text = "objectTypes = {\n"
    for place in ("", "transport_"):
        text += f'\tpdxmesh = {{\n\t\tname = "lok_infantry_puffian_{place}mesh"\n\t\tfile = "gfx/models/units/infantry_puffian/lok_infantry_puffian.mesh"\n'
        text += "".join(f'\t\tanimation = {{ id = "{ids.get(c, c)}" type = "lok_infantry_puffian_{place}{ids.get(c, c)}" }}\n' for c in CLIPS) + "\t}\n"
    (entities / "z_lok_infantry_puffian.gfx").write_bytes((text + "}\n").replace("\n", "\r\n").encode())
    path = entities / "z_lok_infantry_puffian.asset"
    old = path.read_bytes().decode() if path.exists() else ""
    generated = old[old.index("# Generated by"):] if "# Generated by" in old else ""  # Nations, by the install scripts
    armed = "".join(f'entity = {{ clone = "lok_infantry_puffian_entity" name = "lok_infantry_puffian_{n}_entity" attach = {{ name = "rifle1" Right_Hand_node = "{gun}" }} }}\n'
                    for n, gun in (("coilgun", "lok_coilgun_right_entity"), ("railgun", "lok_railgun_right_entity"), ("anti_tank", "lok_rpg7_entity")))
    path.write_bytes((ENTITY + armed + 'entity = { clone = "lok_infantry_puffian_entity" name = "lok_infantry_puffian_transport_entity" pdxmesh = "lok_infantry_puffian_transport_mesh" }\n'
                      + 'entity = { clone = "lok_infantry_puffian_transport_entity" name = "lok_infantry_puffian_transport_coilgun_entity" attach = { name = "rifle1" Right_Hand_node = "lok_coilgun_right_entity" } }\n'
                      + ("\n" if generated else "")).replace("\n", "\r\n").encode() + generated.encode())
    (folder / "credits.txt").write_bytes(CREDITS.replace("\n", "\r\n").encode())
    print("Installed", len(rows), "clips in", folder)


# The game's attack is an advance and defend stands still, like the human soldier.
ENTITY = """entity = {
	name = "lok_infantry_puffian_entity"
	pdxmesh = "lok_infantry_puffian_mesh"
	scale = 1.0
	default_state = "idle"
	state = { name = "idle" animation = "idle" animation_blend_time = 0.3 }
	state = { name = "move" animation = "move" animation_blend_time = 0.3 event = { sound = { soundeffect = "infantry_move_animation" } } }
	state = { name = "attack" animation = "charge_mg_shoot" animation_blend_time = 0.0 looping = no next_state = "attack" }
	state = { name = "defend" animation = "attack" animation_blend_time = 0.3 }
	state = { name = "support_attack" animation = "attack" animation_blend_time = 0.3 }
	state = { name = "retreat" animation = "retreat" animation_blend_time = 0.3 }
	state = { name = "training" animation = "training" animation_blend_time = 0.3 }
	state = { name = "death" animation = "death" animation_blend_time = 0.3 looping = no }
	attach = { name = "rifle1" Right_Hand_node = "GER_infantry_weapon_mg_right_entity" }
}
"""
CREDITS = """Puffian infantry
Model, textures and clips made for Legacy of Kattail by agent_tools/puffian_infantry.py, after the mod's Puffian portraits.
Grenade: Mk2 Grenade by LonesomeDucky, https://opengameart.org/content/mk2-grenade, CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/). Resized.
Pistol: Hearts of Iron IV by Paradox Development Studio (GER_army_weapon_pistol). For local testing with the installed game and Legacy of Kattail.
"""
if install:
    export()
    sys.exit()
if clips_only:
    if run(*CLIPS):
        sys.exit("A render failed.")
    moving()
    print("Wrote", OUT)
    sys.exit()
quick = "--quick" in sys.argv
if run(*(JOBS[:1] if quick else JOBS)):
    sys.exit("A render failed.")

frames = OUT / "frames"
views = [Image.open(frames / f"view_{n}.png").convert("RGB") for n in ("front", "three", "side", "back", "face", "map", "attack", "move")]
w, h = views[0].size
sheet = Image.new("RGB", (w * 4, h * 2))
for k, view in enumerate(views):
    sheet.paste(view, (k % 4 * w, k // 4 * h))
sheet.save(OUT / "sheet.png")
if not quick:
    moving()
    Image.open(frames / "view_lineup.png").convert("RGB").save(OUT / "lineup.png")
print("Wrote", OUT)
