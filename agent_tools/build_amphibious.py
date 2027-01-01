"""Amphibious versions of the light, medium and heavy tank: side floats, a raised bow vane, a snorkel and water jets.

    python agent_tools/build_amphibious.py            source meshes and atlases in the vehicle_camo cache
    python agent_tools/build_amphibious.py --install  the entity files and animations of the three units
    python agent_tools/vehicle_camo.py prepare paint render sheet --only light_amphibious medium_amphibious heavy_amphibious
    python agent_tools/tank_blueprints.py pose draw   the designer drawings, then run install_camo.py

The hulls are the mod's installed tanks with their skeleton, so they use the clips of the plain tanks. The added parts are drawn
here, without any other source. Coordinates are those of the PDX mesh: x sideways, y up, z towards the rear.
Run vehicle_camo.py prepare for the three tanks first.
"""
import struct
import sys

import numpy as np
from PIL import Image

import blueprint_lines as B
import unit_layout as L
import vehicle_camo as V

# Deck height and the hull's ends (nose, tail), half width of the hull, height of the floats, vane (height, lean) and snorkel (place, top).
HULLS = {
    "light_tank": dict(ends=(-5.65, 5.45), side=2.55, floats=(1.35, 3.1), vane=(1.5, 2.9), snorkel=(3.9, 5.9), jet=(1.15, .62)),
    "medium_tank": dict(ends=(-3.62, 3.62), side=1.76, floats=(.72, 1.6), vane=(.8, 1.95), snorkel=(3.05, 3.2), jet=(.72, .36)),
    "heavy_tank": dict(ends=(-4.1, 4.05), side=2.36, floats=(.62, 1.5), vane=(.7, 1.85), snorkel=(3.3, 3.6), jet=(.62, .38)),
}


def prism(outline, x, x2):
    """An outline of (z, y) points, drawn out from x to x2. The outline has to be convex."""
    o = np.asarray(outline, float)
    ends = [np.column_stack([np.full(len(o), v), o[:, 1], o[:, 0]]) for v in (x, x2)]
    faces = [[e[0], e[i], e[i + 1]] for e in ends for i in range(1, len(o) - 1)]
    for i in range(len(o)):
        j = (i + 1) % len(o)
        faces += [[ends[0][i], ends[0][j], ends[1][j]], [ends[0][i], ends[1][j], ends[1][i]]]
    return np.array(faces)


def parts(name):
    """(triangles of a convex piece, painted) for everything that is added."""
    s = HULLS[name]
    nose, tail = s["ends"]
    length, (low, high) = tail - nose, s["floats"]
    tall, out = high - low, []
    for side in (-1, 1):
        x, x2 = side * (s["side"] - .02), side * (s["side"] + tall * .42)
        a, b = nose + length * .05, tail - length * .03
        n = 5  # Separate cells with dark joints between them.
        for k in range(n):
            z, z2 = (a + (b - a) * (k + t) / n for t in (.018, .982))
            front, back = (tall * .55 if k == 0 else 0), (tall * .3 if k == n - 1 else 0)
            out.append((prism([(z + front, low), (z2 - back, low), (z2, low + tall * .35), (z2, high), (z, high), (z, low + tall * .6)], x, x2), True))
        out.append((prism([(a + tall * .6, low + tall * .08), (b - tall * .35, low + tall * .08), (b - tall * .1, high - tall * .08), (a + tall * .2, high - tall * .08)], x, x2 - side * tall * .07), False))
        # A rail along the floats and the jet at the back.
        out.append((prism([(a + tall * .1, low + tall * .6), (b - .05, low + tall * .6), (b - .05, low + tall * .72), (a + tall * .1, low + tall * .72)], x2 - side * .01, x2 + side * tall * .06), False))
        y, r = s["jet"]
        for z, z2, size in ((-.15, .55, 1.), (.55, .95, .8)):
            out.append((B.lathe([(tail + z * r * 2, 0), (tail + z * r * 2, r * size), (tail + z2 * r * 2, r * size), (tail + z2 * r * 2, 0)], 20, axis="z") + [side * s["side"] * .62, y, 0], False))
    # The vane stands ahead of the nose, held by two struts.
    y, y2 = s["vane"]
    lean, thick, wide = (y2 - y) * .75, (y2 - y) * .11, s["side"] * .96
    out.append((prism([(nose - .05, y), (nose - lean, y2), (nose - lean + thick, y2 + thick * .3), (nose - .05 + thick * 1.4, y)], -wide, wide), True))
    for side in (-1, 1):
        out.append((B.tube([(side * wide * .9, y2 - thick, nose - lean * .85), (side * wide * .9, (y + y2) / 2, nose + lean * .5)], thick * .55, 8), False))
    # Snorkel with a cap, and a shorter exhaust beside it.
    z, top = s["snorkel"]
    for x, scale in ((-.45, 1.), (.45, .8)):
        r, high2 = length * .019, high + (top - high) * scale
        at = np.array([x * s["side"], 0, z])
        out.append((B.lathe([(high - .2, 0), (high - .2, r), (high2, r), (high2, 0)], 16) + at, True))
        out.append((B.lathe([(high2, 0), (high2, r * 1.55), (high2 + r * 1.5, r * 1.55), (high2 + r * 1.9, r * .6), (high2 + r * 1.9, 0)], 16) + at, False))
    return out


def locator(name, place, bone):
    """A point for effects at the end of a mesh file."""
    text = bone.encode() + b"\0"
    entry = b"[[" + name.encode() + b"\0"
    for key, values in (("p", place), ("q", (0, 0, 0, 1))):
        entry += b"!" + bytes([len(key)]) + key.encode() + b"f" + struct.pack(f"<I{len(values)}f", len(values), *values)
    return entry + b"!\x02pas" + struct.pack("<II", 1, len(text)) + text


def build(size):
    tank, name = f"{size}_tank", f"{size}_amphibious"
    data, a = V.read_mesh(L.model(tank))
    t = a["p"][a["tri"]]
    way = np.sign((np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * a["n"][a["tri"][:, 0]]).sum(1).mean())
    new = {k: [a[k]] for k in ("p", "n", "ta", "ix", "w")}
    new["u0"] = [a["u0"] * [.5, 1]]  # The tank's texture is the left half of the atlas, plain colours the right.
    tris, count = [a["tri"]], len(a["p"])
    hull = np.nonzero(a["ix"][np.arange(len(a["ix"])), a["w"].argmax(1)] == 1)[0][0]
    for piece, painted in parts(tank):
        centre = piece.reshape(-1, 3).mean(0)
        normal = np.cross(piece[:, 1] - piece[:, 0], piece[:, 2] - piece[:, 0])
        keep = np.linalg.norm(normal, axis=1) > 1e-8
        piece, normal = piece[keep], normal[keep]
        outward = np.sign((normal * (piece.mean(1) - centre)).sum(1))
        outward[outward == 0] = 1
        piece = np.where((outward * way < 0)[:, None, None], piece[:, ::-1], piece)
        normal *= (outward / np.linalg.norm(normal, axis=1))[:, None]
        n = len(piece) * 3
        new["p"].append(piece.reshape(-1, 3)), new["n"].append(normal.repeat(3, 0)), new["u0"].append(np.tile([.75, .25 if painted else .75], (n, 1)))
        for key in ("ta", "ix", "w"):
            new[key].append(np.tile(a[key][hull], (n, 1)))
        tris.append(np.arange(count, count + n).reshape(-1, 3))
        count += n
    arrays = {k: np.concatenate(v).astype(a[k].dtype) for k, v in new.items()}
    arrays["tri"] = np.concatenate(tris).astype("<i4")
    path = V.CACHE / f"{name}_source.mesh"
    V.write_mesh(path, data, arrays, f"{name}.dds")
    nose, water = HULLS[tank]["ends"][0], sum(HULLS[tank]["floats"]) / 2
    path.write_bytes(path.read_bytes() + locator("front_moving_water_effect", (0., water, nose - .1), "root" if size == "light" else "hull"))

    store, side = np.load(V.CACHE / f"{tank}_bake.npz"), V.SIZE
    base, painted = store["base"].copy(), store["painted"]
    base[painted] = 90  # Leftovers of an old camouflage would shine through the new one.
    atlas, mask = Image.new("RGB", (side * 2, side), (90, 90, 90)), Image.new("L", (side * 2, side), 0)
    atlas.paste(Image.fromarray(base), (0, 0))
    mask.paste(Image.fromarray((painted * 255).astype(np.uint8)), (0, 0))
    atlas.paste(V.METAL, (side, side // 2, side * 2, side))
    mask.paste(255, (side, 0, side * 2, side // 2))
    atlas.save(V.CACHE / f"{name}_atlas.dds")
    mask.save(V.CACHE / f"{name}_atlas.mask.png", compress_level=1)
    print(name, len(a["tri"]), "to", len(arrays["tri"]), "triangles")


SOUND = {"light": ("tank_engine_light_move", "light_armour_fire"), "medium": ("tank_engine_medium_move", "medium_armour_fire"), "heavy": ("tank_engine_medium_move", "medium_armour_fire")}
CLIPS = {"light": "lok_light_tank_{}", "medium": "lok_leopard_{}_animation", "heavy": "lok_heavy_tank_{}"}
SCALE = {"light": .5, "medium": 1.2, "heavy": 1.4}  # Of the plain tanks.


def entity(size):
    move, fire = SOUND[size]
    drive = f'\t\tevent = {{ trigger_once = yes sound = {{ soundeffect = "{move}" }} }}\n'
    shot = (f'\t\tevent = {{ time = 0 node = "barrel" particle = "light_tank_attack_barrel_particle" keep_particle = yes sound = {{ soundeffect = "{fire}" }} }}\n'
            '\t\tevent = { time = 0 node = "barrel" particle = "light_tank_attack_barrel_smoke_particle" keep_particle = yes }\n')
    water = '\t\tevent = { time = 0 node = "front_moving_water_effect" particle = "amphibious_move_water_particle" keep_particle = yes trigger_once = yes }\n'
    states = [("idle", "idle", ""), ("training", "idle", ""), ("move", "move", drive), ("retreat", "move", drive), ("attack", "attack", shot), ("defend", "attack", shot),
              ("support_attack", "attack", shot), ("naval_move", "move", water + drive), ("naval_attack", "attack", water + shot)]
    out = f'entity = {{\n\tname = "lok_{size}_amphibious_entity"\n\tpdxmesh = "lok_{size}_amphibious_mesh"\n\tdefault_state = "idle"\n'
    for name, clip, events in states:
        out += f'\tstate = {{ name = "{name}" animation = "{clip}" animation_blend_time = 0.3' + (f"\n{events}\t}}\n" if events else " }\n")
    return out + f"\tscale = {SCALE[size]}\n}}\n"


def install(size):
    """The hand-written part of the entity files. install_camo.py adds the mesh, textures and colours."""
    name = f"{size}_amphibious"
    names = {k: CLIPS[size].format({"move": "moving"}.get(k, k) if size == "medium" else k) for k in ("idle", "move", "attack")}
    lines = "".join(f'\t\tanimation = {{ id = "{k}" type = "{v}" }}\n' for k, v in names.items())
    meshes = f'objectTypes = {{\n\tpdxmesh = {{\n\t\tname = "lok_{name}_mesh"\n\t\tfile = "{L.path(name, f"lok_{name}.mesh")}"\n{lines}\t}}\n}}\n'
    L.model(name).parent.mkdir(parents=True, exist_ok=True)
    source = L.model(f"{size}_tank").with_name("credits.txt").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n", 1)[1]
    source = source.replace("The full list of credits", "    Based on that tank. Legacy of Kattail added the floats, bow vane, snorkels and water jets\n    (agent_tools/build_amphibious.py).\n\nThe full list of credits")
    for path, text in ((L.entity_file(name, ".gfx"), meshes), (L.entity_file(name, ".asset"), entity(size)), (L.model(name).with_name("credits.txt"), f"Amphibious {size} tank\n{source}")):
        path.write_bytes(text.replace("\n", "\r\n").encode())
        print("Wrote", path.relative_to(V.ROOT))


if __name__ == "__main__":
    for kind in ("light", "medium", "heavy"):
        install(kind) if "--install" in sys.argv else build(kind)
