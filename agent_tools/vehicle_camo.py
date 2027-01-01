"""Render land vehicles, mechs and their icons in several camouflage schemes.

    python agent_tools/vehicle_camo.py all                    prepare, paint, render, sheet
    python agent_tools/vehicle_camo.py paint render sheet     after editing a scheme
    python agent_tools/vehicle_camo.py all --only himars light_spg
    python agent_tools/vehicle_camo.py export --dest FOLDER   DDS textures, meshes and icons

See vehicle_camo.md. The installed models and icons are only read, never changed.
"""
import argparse
import json
import os
import struct
import subprocess
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import binary_dilation, binary_opening, distance_transform_edt, gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(os.environ.get("HOI4_ROOT", "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
BLENDER = Path(os.environ.get("BLENDER", "C:/Program Files/Blender Foundation/Blender 4.3/blender.exe"))
UNITS = ROOT / "gfx/models/units"
SOURCES = ROOT / "agent_tools/model_sources"  # Unpainted meshes and textures of the table below.
CACHE = ROOT / "agent_tools/cache/vehicle_camo"
OUTPUT = ROOT / "agent_tools/output/vehicle_camo"
PROFILES = "gfx/interface/equipmentdesigner/tanks/lok_profiles/"
TECH = "gfx/interface/technologies/"
SIZE = 2048
SMALL, GLOW = 1024, 512  # Texture size of every pattern outside FULL_SIZE, a quarter of the file (user decision).
FULL_SIZE = ("woodland", "desert", "tundra", "grey")
WORKERS = min(8, max(1, (os.cpu_count() or 4) // 2))  # Each needs about 1 GB.

# Base colour, then patches painted over it as (colour, share of the surface, seed).
# Avoid black patches: they stand out too much on the map (user preference).
SCHEMES = {
    "woodland": ((80, 90, 56), [((103, 108, 71), .20, 14), ((60, 70, 46), .32, 8),
                                ((88, 70, 49), .27, 3), ((67, 56, 42), .07, 30)]),
    "desert": ((166, 145, 106), [((187, 168, 129), .24, 14), ((137, 125, 86), .20, 8),
                                 ((124, 95, 65), .24, 3), ((104, 79, 56), .05, 30)]),
    "tundra": ((160, 165, 158), [((201, 204, 199), .30, 14), ((118, 126, 107), .27, 8),
                                 ((113, 99, 80), .17, 3), ((88, 92, 86), .06, 30)]),
    "grey": ((92, 95, 96), []),
    "4bo": ((84, 100, 65), []),
    # "stripes" holds the stripe colour, the share it covers and a seed, painted over the base colour.
    "zebra_muted": ((178, 164, 132), dict(stripes=((108, 91, 70), .47, 5))),
    # Ship dazzle: straight dark bands that kink from one panel to the next. "dazzle" holds the grey of every other panel, the dark colour and a seed.
    "dazzle": ((208, 208, 202), dict(dazzle=((128, 131, 134), (36, 38, 44), 7))),
    # "patches" are blotches as above. Six muted colours of 7.7% each overlap a little and cover about 40% of the blotchy grey (user decision).
    "party": ((124, 128, 131), dict(patches=[((92, 96, 100), .36, 14), ((66, 69, 74), .24, 8),
                                             ((196, 78, 84), .077, 101), ((212, 140, 70), .077, 202), ((216, 192, 88), .077, 303),
                                             ((92, 164, 102), .077, 404), ((74, 134, 188), .077, 505), ((184, 94, 166), .077, 606)])),
}
# Looks that are only previewed or stored. Name them with --schemes: export and the installers skip them.
# "lamps" is the colour that replaces bare grey metal. The mask is saved as _glow.png and exported in the blue channel of a normal map, which the
# game's shader lights up at night. Tyres, wheels and tracks stay as they are (user decision).
PROPOSALS = {
    # Was installed for a day and removed (user decision). Kept here so that it can be painted again.
    "neon": ((124, 128, 131), dict(patches=[((92, 96, 100), .36, 14), ((66, 69, 74), .24, 8)], lamps=(0, 205, 235))),
    # Replaced by dazzle (user decision).
    "zebra": ((205, 201, 188), dict(stripes=((46, 43, 41), .50, 5))),
}
PATCHES_PER_LENGTH = 4.9
STRIPES_PER_LENGTH = 11
DAZZLE_PANELS, DAZZLE_BANDS = 6, 17
FINER_STRIPES = {"artillery": 1.9}  # Its barrel makes it long, so the usual stripes would be wide. Mechs get 1.7.
# Missiles keep their own metal in lamp colours (user decision): numbers of the solid parts that are bodies, which get thin lit rings, and fins.
# None finds the rockets and launch tubes by shape.
MISSILES = {"anti_air": ((1, 2), (*range(10, 18), *range(32, 36), *range(38, 46))), "armored_car_missile": ((22, 23), ()), "apache": (tuple(range(15, 23)), ()),
            **{f"{size}_thermobaric": (None, ()) for size in ("light", "medium", "heavy", "atomic")}}
MISSILE_RINGS = ((.31, .345), (.955, 1.01))  # Along the body, from the nose.
SEAM_WIDTH = .0045
METAL, TRACK, LAMP, GLASS = (57, 58, 59), (42, 39, 36), (226, 210, 92), (50, 62, 70)

# paint says which parts take camouflage: "chroma" (coloured, not grey, per solid part),
# "texel" (same, per pixel), "all", "mask" (an image), or a limit on the old UVs such as ("v", .875).
# camo_parts overrides paint: only these solid parts are painted, the rest is bare metal.
# Part numbers come from vehicle_parts.py. lamps are light parts and seams is the width of
# the dark line on hard edges, in model units (by default a share of the vehicle's length).
# strays also paints leftover pixels of an old camouflage above this colour strength.
# detail keeps panel shading from the old texture. view is the icon camera direction.
SIDE = (-1, 0, .05)
VEHICLES = {
    "light_tank": dict(label="Light tank (Bradley)", mesh="tanks/generic_tank_light", texture="tanks/bradley_diffuse",
                       idle="light_tank/lok_light_tank_idle", icon=PROFILES + "lok_light_tank_{}.dds", unwrap=False),
    "light_spg": dict(label="Light SPG (PLL-05)", mesh="modern/pll05", texture="modern/pll05_diffuse",
                      idle="light_spg/lok_light_spg_idle", icon=PROFILES + "lok_light_spg_{}.dds", paint=("v", .5)),
    "light_spaa": dict(label="Light SPAA (Shilka)", mesh="modern/shilka", texture="modern/shilka_diffuse",
                       idle="light_spaa/lok_light_spaa_idle", icon=PROFILES + "lok_light_spaa_{}.dds", unwrap=False),
    "medium_tank": dict(label="Medium tank (Leopard 2)", mesh="tanks/generic_tank_medium", texture="tanks/leopard_woodland",
                        idle="medium_tank/lok_medium_tank_idle", icon=PROFILES + "lok_medium_tank_{}.dds"),
    "medium_spg": dict(label="Medium SPG (Akatsiya)", mesh="modern/akatsiya", texture="modern/akatsiya_diffuse",
                       idle="medium_spg/lok_medium_spg_idle", icon=PROFILES + "lok_medium_spg_{}.dds", strays=26),
    "medium_spaa": dict(label="Medium SPAA (Gepard)", mesh="modern/gepard", texture="modern/gepard_diffuse",
                        idle="medium_spaa/lok_medium_spaa_idle", icon=PROFILES + "lok_medium_spaa_{}.dds", unwrap=False),
    "heavy_tank": dict(label="Heavy tank (Siegebreaker)", mesh="tanks/generic_tank_heavy", texture="tanks/siegebreaker_diffuse",
                       idle="heavy_tank/lok_heavy_tank_idle", icon=PROFILES + "lok_heavy_tank_{}.dds", paint="texel", fill=9),
    "mechanized": dict(label="Mechanized (M113)", mesh="modern/lok_m113", texture="modern/lok_m113_diffuse",
                       icon=TECH + "mechanized_equipment_{}.dds"),
    "amphibious_mechanized": dict(label="Amphibious mechanized (BTR-82A)", mesh=CACHE / "btr82_source", texture=CACHE / "btr82_palette",
                                  idle=CACHE / "btr82_idle", icon=TECH + "mechanized_equipment_{}.dds", tiers=[1, 2, 3],
                                  camo_parts=[0, 10, 11, 12, 13, 22, 23, 24, 25, 26, 27, 31, 32, 33, 34, 35, 36, 45, 46, 52, 53],
                                  lamps=[54, 55]),
    "motorized": dict(label="Motorized (Ural)", mesh="modern/lok_ural", texture="modern/lok_ural_diffuse",
                      icon=TECH + "motorized_equipment_{}.dds", tiers=[1, 2, 3], icons={2: TECH + "tech_trucks2.dds", 3: TECH + "tech_trucks3.dds"}, paint="texel", detail=1),
    "himars": dict(label="Rocket artillery (HIMARS)", mesh="modern/himars", texture="modern/himars_diffuse",
                   idle="rocket_artillery/lok_rocket_artillery_idle", icon=PROFILES + "lok_himars_{}.dds", paint=("v", .875)),
    "artillery": dict(label="Towed artillery (2A65 Msta)", mesh="modern/msta", texture="modern/msta_diffuse", idle="artillery/lok_artillery_idle", tiers=[None],
                      view=(-1, -.8, .15), camo_parts=[1, 2, 3, 4, 5, 8, 9, 13, 14]),
    "landcruiser": dict(label="Landcruiser", mesh="modern/landcruiser", texture="modern/landcruiser_diffuse",
                        idle="landcruiser/lok_landcruiser_idle", icon=PROFILES + "lok_landcruiser.dds", tiers=[None], unwrap=False,
                        camo_parts=[0, 1, 2, 6, 7, 8, 9, 10, 12, 13, 14, 15], seams=.05),
    "light_mech": dict(label="Light mech", mesh="mech_walker/mech_walker", texture="tanks/ENG_tank_light_diffuse",
                       idle="light_mech/lok_light_mech_idle", icon=PROFILES + "lok_infantry_walker_{}.dds",
                       camo_parts=[0, 1, 2, 3, 4, 7, 8, 16, 17, 18, 19], lamps=[60, 61], seams=.07,
                       view=(-1, -.8, .15)),
    "assault_mech": dict(label="Assault mech", mesh="modern/assault_mech", texture="modern/assault_mech_diffuse",
                         idle="assault_mech/lok_assault_mech_idle", icon=PROFILES + "lok_battle_walker_{}.dds",
                         paint="texel", view=(-1, -.8, .15)),
    "heavy_mech": dict(label="Heavy mech (Quadruped)", mesh="modern/quadruped", texture="modern/quadruped_diffuse",
                       idle="heavy_mech/lok_heavy_mech_idle", icon=PROFILES + "lok_siegebreaker_walker_{}.dds",
                       paint=("v", .943), view=(-1, -.8, .15)),
    "super_heavy_mech": dict(label="Super-heavy mech", mesh="mech_walker/super_heavy_mech_walker", texture="mech_walker/Hobart",
                             idle="super_heavy_mech/lok_super_heavy_mech_idle", camo_parts=[0, 2, 3, 4, 5, 13, 14, 15, 16, 17, 18],
                             lamps=[52, 53], detail=.6,
                             view=(-1, -.8, .15)),
}

# build_ground_units.py makes these meshes and their clips.
for _name, _label, _atlas, _more in (
        ("armored_car", "Armored car (HMMWV, turret)", "hmmwv", dict(icon=TECH + "motorized_equipment_1.dds", tiers=[1, 2, 3])),
        ("armored_car_missile", "Anti-tank armored car (HMMWV, missiles)", "hmmwv", dict(frame=(8, 106, 3, 54), tiers=[None])),
        ("aerocar", "Prototype Aerocar", "aerocar", dict(frame=(4, 121, 4, 52), tiers=[None])),
        ("anti_air", "Towed anti-air (Hawk)", "hawk", dict(view=(-1, -.62, .3), tiers=[1, 2, 3, 4]))):
    VEHICLES[_name] = dict(label=_label, mesh=CACHE / f"{_name}_source", texture=CACHE / f"{_atlas}_atlas", paint="texel", detail=.6, keep_red=True, **_more)


# build_atomic_units.py makes these meshes. The upper half of their atlases takes the camouflage.
for _name, _label, _more in (("atomic_tank", "Atomic Tank", dict(frame=(8, 136, 3, 50), keep_red=1.42, detail=.6)),
                             ("atomic_mech", "Atomic Mech", dict(view=(-1, -.8, .15), keep_red=False, detail=.2))):
    VEHICLES[_name] = dict(label=_label, mesh=CACHE / f"{_name}_source", texture=CACHE / f"{_name}_atlas", paint=("v", .5),
                           tiers=[None], **_more)


# build_spg.py makes these from the hulls and guns above.
for _name, _label in (("heavy_spg", "Heavy SPG (Siegebreaker, after the 2S7 Pion)"), ("atomic_spg", "Atomic SPG (twin howitzers)")):
    VEHICLES[_name] = dict(label=_label, mesh=CACHE / f"{_name}_source", texture=CACHE / f"{_name}_atlas", idle=CACHE / f"{_name}_idle",
                           paint="mask", detail=.6 if _name.startswith("atomic") else 0,
                           **(dict(icon=PROFILES + "lok_heavy_tank_{}.dds", frame=(8, 106, 2, 50)) if _name == "heavy_spg" else dict(frame=(6, 138, 2, 50), tiers=[None])))
# build_thermobaric.py makes these. The first three share the numbered icons of their tanks.
for _name, _label, _icon in (("light_thermobaric", "Light thermobaric vehicle", "lok_light_tank_{}.dds"), ("medium_thermobaric", "Medium thermobaric vehicle", "lok_medium_tank_{}.dds"),
                             ("heavy_thermobaric", "Heavy thermobaric vehicle (Siegebreaker)", "lok_heavy_tank_{}.dds"), ("atomic_thermobaric", "Atomic thermobaric vehicle", None),
                             ("em_howitzer", "Heavy Electromagnetic Howitzer", None), ("em_spg", "Mobile Electromagnetic Siege Artillery", None)):
    VEHICLES[_name] = dict(label=_label, mesh=CACHE / f"{_name}_source", texture=CACHE / f"{_name}_atlas", idle=CACHE / f"{_name}_idle",
                           paint="mask", detail=.6 if _name.startswith("atomic") else 0, **(dict(icon=PROFILES + _icon, frame=(8, 106, 1, 55)) if _icon else dict(frame=(6, 138, 2, 53), tiers=[None])))
# build_amphibious.py makes these from the tanks above.
for _name, _label in (("light", "Amphibious IFV (Bradley)"), ("medium", "Amphibious MBT (Leopard 2)"), ("heavy", "Amphibious Siegebreaker")):
    VEHICLES[f"{_name}_amphibious"] = dict(label=_label, mesh=CACHE / f"{_name}_amphibious_source", texture=CACHE / f"{_name}_amphibious_atlas", paint="mask",
                                           idle=f"{_name}_tank/lok_{_name}_tank_idle", icon=PROFILES + f"lok_{_name}_tank_{{}}.dds", frame=(4, 108 if _name == "light" else 134, 1, 51))


# --- PDX mesh files -------------------------------------------------------------------

def tokens(data):
    """Yield (start, end, name, kind, payload start, count) for each property."""
    at = 4
    while at < len(data):
        if data[at] == ord("["):
            at = data.index(b"\0", at) + 1
            continue
        if data[at] != ord("!"):
            raise ValueError(f"Unexpected byte in mesh at {at}")
        start, length = at, data[at + 1]
        name = data[at + 2:at + 2 + length].decode()
        kind = chr(data[at + 2 + length])
        at += 3 + length
        count, = struct.unpack_from("<I", data, at)
        at += 4
        payload = at
        if kind == "s":
            for _ in range(count):
                at += 4 + struct.unpack_from("<I", data, at)[0]
        else:
            at += 4 * count
        yield start, at, name, kind, payload, count


WIDTH = {"p": 3, "n": 3, "ta": 4, "u0": 2, "u1": 2, "u2": 2, "u3": 2, "tri": 3, "ix": 4, "w": 4}


def read_mesh(path):
    data = path.read_bytes()
    assert data[:4] == b"@@b@", path
    arrays = {}
    for _, _, name, kind, payload, count in tokens(data):
        if name in WIDTH and name not in arrays and kind in "if":
            arrays[name] = np.frombuffer(data, "<f4" if kind == "f" else "<i4", count, payload).reshape(-1, WIDTH[name]).copy()
    return data, arrays


def write_mesh(path, data, arrays, diffuse):
    """Swap the first mesh's arrays and its texture names. Everything else stays as is."""
    out, last, seen = bytearray(), 0, set()
    names = {"diff": diffuse, "n": "fleet_normal.dds", "spec": "fleet_spec.dds"}
    for start, end, name, kind, _, count in tokens(data):
        body = None
        if name in arrays and name not in seen and kind in "if":
            flat = arrays[name].ravel()
            body = struct.pack("<I", flat.size) + flat.astype("<f4" if kind == "f" else "<i4").tobytes()
            seen.add(name)
        elif kind == "s" and name in names and count == 1:
            text = names[name].encode() + b"\0"
            body = struct.pack("<II", 1, len(text)) + text
        if body is not None:
            out += data[last:start] + b"!" + bytes([len(name)]) + name.encode() + kind.encode() + body
            last = end
    assert seen == set(arrays), set(arrays) - seen
    path.write_bytes(bytes(out + data[last:]))


def weld(points):
    return np.unique(points.round(4), axis=0, return_inverse=True)[1].ravel()


def parts(p, tri):
    """Number the connected solid parts of a mesh from largest to smallest."""
    corner = weld(p)[tri]
    links = coo_matrix((np.ones(corner.size), (corner.ravel(), np.repeat(corner[:, :1], 3, 1).ravel())), (corner.max() + 1,) * 2)
    label = np.unique(connected_components(links, directed=False)[1][corner[:, 0]], return_inverse=True)[1]
    e = p[tri]
    area = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1) / 2
    order = np.argsort(-np.bincount(label, area), kind="stable")
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    return rank[label]


def hard_edges(p, tri):
    """For each triangle, which edge opposite corner 0, 1 and 2 is a crease or an open border."""
    corner = weld(p)[tri]
    e = p[tri]
    normal = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    edges = np.sort(np.stack([corner[:, [1, 2]], corner[:, [2, 0]], corner[:, [0, 1]]], 1), -1).reshape(-1, 2)
    _, edge, count = np.unique(edges, axis=0, return_inverse=True, return_counts=True)
    edge = edge.ravel()
    total = np.zeros((len(count), 3))
    np.add.at(total, edge, np.repeat(normal, 3, 0))
    # Two unit normals that agree within about 35 degrees add up to more than 1.9.
    return ((count != 2) | (np.linalg.norm(total, axis=1) < 1.9))[edge].reshape(-1, 3)


def landcruiser_finish(points, part, painted, tone, line):
    """Bare lower skirts, dark running gear and panel joints along the track guards."""
    x, y, z = np.abs(points[:, 0]), points[:, 1], points[:, 2]
    guard = (part == 0) & (x > 2.3) & (y < 2.45)
    painted[guard & (y < .95)] = False
    tone[~painted & (x > 2.3) & (y < 1.9) & (part != 0)] = TRACK
    joint = guard & (x > 3.3) & (np.abs((z + .6) % 1.2 - .6) < .035)
    line[joint | (guard & (x > 3.3) & (np.abs(y - .95) < .04))] = .5
    # Bolts down each joint and grille slats on the rear deck.
    bolt = guard & (x > 3.3) & (np.abs(np.abs((z + .6) % 1.2 - .6) - .13) < .03) & (np.abs((y % .36) - .18) < .03)
    line[bolt] = .55
    line[(part == 5) & (np.abs((z % .24) - .12) < .05)] = .5


def light_mech_finish(points, part, painted, tone, line):
    """Panel joints across the two big armour boxes."""
    x, y, z = points.T
    line[(part == 0) & (np.abs(z - .9) < .04)] = .5
    line[(part == 1) & (np.abs(y - 11.9) < .035)] = .5


def tyres(points, wheels, painted, tone, line, centres, radius, hub):
    """Dark rubber with tread blocks around a painted hub."""
    for k, (y, z) in zip(wheels, centres):
        dy, dz = points[:, 1] - y, points[:, 2] - z
        r = np.hypot(dy, dz)
        painted[k & (r < hub)] = True
        rubber = k & (r >= hub)
        painted[rubber] = False
        tone[rubber] = TRACK
        tread = rubber & (r > radius * .87) & ((np.arctan2(dy, dz) / np.pi * 13) % 1 < .34)
        line[tread] = .55
        line[k & (np.abs(r - hub) < radius * .03)] = .45


def btr_finish(points, part, painted, tone, line):
    """Tyres, dark underside, glass, engine grilles, exhausts, rear lights and panel joints."""
    x, y, z = np.abs(points[:, 0]), points[:, 1], points[:, 2]
    axles = {4: -2.245, 3: -2.245, 6: -.875, 9: -.875, 7: .875, 8: .875, 2: 2.245, 5: 2.245}
    tyres(points, [part == k for k in axles], painted, tone, line, [(.605, c) for c in axles.values()], .605, .345)
    tone[np.isin(part, [1, 16, 17, 18, 19])] = TRACK
    tone[np.isin(part, [28, 29, 44, 47, 48, 66])] = GLASS
    tone[np.isin(part, [58, 59])] = (112, 38, 32)
    line[np.isin(part, range(38, 44)) & ((z % .12) < .05)] = .5
    # Joints between the bow, troop and engine sections, and a vent on the deck hatches.
    hull = part == 0
    line[hull & (y > 1.2) & ((np.abs(z - 1.1) < .014) | (np.abs(z + 1.95) < .014))] = .55
    line[np.isin(part, [24, 25]) & (np.abs((z % .13) - .065) < .018)] = .6


def msta_finish(points, part, painted, tone, line):
    """Tyres, and the two halves of the shield split into plates."""
    tyres(points, [(part == 6) | (part == 7)], painted, tone, line, [(.785, 3.595)], .505, .25)
    shield = np.isin(part, [8, 9])
    line[shield & (np.abs(np.abs(points[:, 0]) - .74) < .008)] = .55
    line[np.isin(part, [2, 3]) & (np.abs((points[:, 2] % 1.1) - .55) < .012)] = .6


def akatsiya_finish(points, part, painted, tone, line):
    """Track links on the rebuilt belts."""
    x, y, z = np.abs(points[:, 0]), points[:, 1], points[:, 2]
    # The belts are the only large parts that lie within the track width.
    size = np.bincount(part, minlength=part.max() + 1)
    inside = np.bincount(part, weights=(x > 1.47) & (x < 2.40) & (y < 2), minlength=len(size)) >= size - .5
    long = np.zeros(len(size), bool)
    for k in np.nonzero(inside & (size > 200))[0]:
        long[k] = np.ptp(z[part == k]) > 10
    belt = long[part]
    painted[belt] = False
    tone[belt] = TRACK
    steep = belt & (np.abs(z) > 5.1)
    line[belt & ~steep & ((z % .26) < .07)] = .5
    line[steep & ((y % .26) < .07)] = .5


FINISH = {"landcruiser": landcruiser_finish, "light_mech": light_mech_finish, "amphibious_mechanized": btr_finish, "artillery": msta_finish, "medium_spg": akatsiya_finish}


def tangents(p, n, uv, faces, old):
    """Tangent frames for new UVs, keeping the exporter's handedness rule."""
    def frame(coords):
        e1, e2 = p[faces[:, 1]] - p[faces[:, 0]], p[faces[:, 2]] - p[faces[:, 0]]
        d1, d2 = coords[:, 1] - coords[:, 0], coords[:, 2] - coords[:, 0]
        det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
        s = np.sign(det)[:, None]
        t, b = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) * s, (e2 * d1[:, :1] - e1 * d2[:, :1]) * s
        return t, np.sign((np.cross(n[faces].mean(1), t) * b).sum(1)), np.abs(det) > 1e-14

    _, sign, good = frame(old["uv"])
    rule = np.sign((sign * old["ta"][old["tri"][:, 0], 3])[good].sum()) or 1
    t, sign, _ = frame(uv[faces])
    total = np.zeros_like(p)
    for k in range(3):
        np.add.at(total, faces[:, k], t)
    hand = np.ones(len(p))
    for k in range(3):
        hand[faces[:, k]] = np.where(sign == 0, 1, sign) * rule
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    total -= n * (total * n).sum(1, keepdims=True)
    length = np.linalg.norm(total, axis=1)
    bad = length < 1e-12
    axis = np.eye(3)[np.abs(n[bad]).argmin(1)]
    total[bad] = axis - n[bad] * (axis * n[bad]).sum(1, keepdims=True)
    total /= np.linalg.norm(total, axis=1, keepdims=True)
    return np.c_[total, hand].astype("<f4")


# --- Stages ---------------------------------------------------------------------------

def texture_path(vehicle):
    for base in (SOURCES, GAME / "gfx/models/units"):
        path = base / f"{VEHICLES[vehicle]['texture']}.dds"
        if path.exists():
            return path
    raise FileNotFoundError(VEHICLES[vehicle]["texture"])


def blender(task, vehicles, **extra):
    """Always one Blender at a time: parallel runs corrupt io_pdx_mesh settings."""
    job = CACHE / f"{task}.json"
    job.write_text(json.dumps(dict(task=task, cache=str(CACHE), size=SIZE, vehicles=vehicles, **extra)))
    run = subprocess.run([str(BLENDER), "-b", "--python-exit-code", "1", "-P",
                          str(ROOT / "agent_tools/vehicle_camo_blender.py"), "--", str(job)],
                         capture_output=True, text=True, errors="replace")
    (CACHE / f"{task}.log").write_text(run.stdout + run.stderr, encoding="utf-8")
    if run.returncode:
        raise SystemExit(f"Blender {task} failed:\n" + (run.stdout + run.stderr)[-3000:])


def split(vehicle):
    """Welded geometry for unwrapping."""
    _, a = read_mesh(SOURCES / f"{VEHICLES[vehicle]['mesh']}.mesh")
    np.savez(CACHE / f"{vehicle}_geometry.npz", p=a["p"], tri=a["tri"], uv=a["u0"][a["tri"]],
             weld=weld(a["p"])[a["tri"]], unwrap=VEHICLES[vehicle].get("unwrap", True))


def bake(vehicle):
    """Transfer the old texture to the new UVs, with paint mask and 3D position per pixel."""
    spec = VEHICLES[vehicle]
    data, a = read_mesh(SOURCES / f"{spec['mesh']}.mesh")
    p, tri, old_uv = a["p"], a["tri"], a["u0"][a["tri"]]
    uv = np.load(CACHE / f"{vehicle}_uv.npy")
    source = np.asarray(Image.open(texture_path(vehicle)).convert("RGB")).astype(np.float32)
    h, w = source.shape[:2]
    base = np.zeros((SIZE, SIZE, 3), np.float32)
    points = np.zeros((SIZE, SIZE, 3), np.float32)
    face = np.full((SIZE, SIZE), -1, np.int32)
    rule = spec.get("paint", "chroma")
    painted = np.zeros((SIZE, SIZE), bool)
    line = np.ones((SIZE, SIZE), np.float32)
    mask = np.asarray(Image.open(texture_path(vehicle).with_suffix(".mask.png")).convert("L")) > 127 if rule == "mask" else None
    hard = hard_edges(p, tri)
    seams = spec.get("seams", np.ptp(p, axis=0).max() * SEAM_WIDTH)
    for index, q in enumerate(uv * SIZE):
        lo, hi = np.floor(q.min(0) - 1).astype(int).clip(0), np.ceil(q.max(0) + 1).astype(int).clip(max=SIZE)
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
        e1, e2 = q[1] - q[0], q[2] - q[0]
        det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-9 or not gx.size:
            continue
        w1 = ((gx - q[0, 0]) * e2[1] - (gy - q[0, 1]) * e2[0]) / det
        w2 = ((gy - q[0, 1]) * e1[0] - (gx - q[0, 0]) * e1[1]) / det
        inside = (w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1)
        # Slivers can miss every pixel centre, so claim the nearest pixel for them.
        if not inside.any():
            inside.flat[np.argmin(np.maximum.reduce([-w1, -w2, w1 + w2 - 1]))] = True
        rows, cols = np.nonzero(inside)
        bary = np.stack([1 - w1 - w2, w1, w2], -1)[inside].clip(0, 1)
        bary /= bary.sum(1, keepdims=True)
        rows, cols = rows + lo[1], cols + lo[0]
        old = bary @ old_uv[index]
        base[rows, cols] = source[(old[:, 1] % 1 * h).astype(int) % h, (old[:, 0] % 1 * w).astype(int) % w]
        points[rows, cols] = bary @ p[tri[index]]
        face[rows, cols] = index
        if seams and hard[index].any():
            e = p[tri[index]]
            sides = np.linalg.norm(e[[2, 0, 1]] - e[[1, 2, 0]], axis=1)
            twice = np.linalg.norm(np.cross(e[1] - e[0], e[2] - e[0]))
            # Narrow triangles would turn fully dark, so scale the line to their height.
            tall = twice / np.maximum(sides, 1e-9)
            gap = (bary * tall)[:, hard[index]] / np.minimum(seams, tall[hard[index]] * .18)
            line[rows, cols] = np.where(gap.min(1) < 1, .58, 1)
        if mask is not None:  # A ready mask beside the texture, made by build_spg.py.
            painted[rows, cols] = mask[(old[:, 1] % 1 * h).astype(int) % h, (old[:, 0] % 1 * w).astype(int) % w]
        elif isinstance(rule, tuple):
            painted[rows, cols] = old[:, "uv".index(rule[0])] < rule[1]
    used = face >= 0
    chroma = base.max(-1) - base.min(-1)
    if rule == "all":
        painted = used.copy()
    elif rule == "texel":
        # fill closes neutral streaks left by an old camouflage inside painted panels.
        reach = spec.get("fill", 3)
        weight = gaussian_filter(used.astype(np.float32), reach)
        vote = gaussian_filter(((chroma > 14) & used).astype(np.float32), reach) / np.maximum(weight, 1e-6)
        painted = used & (vote > .5) & ((base.max(-1) > 28) | ("fill" in spec))
    elif rule == "chroma" and "camo_parts" not in spec:
        part = parts(p, tri)
        amount = np.bincount(part[face[used]], minlength=part.max() + 1)
        share = np.bincount(part[face[used]], chroma[used] > 14, part.max() + 1) / np.maximum(amount, 1)
        painted[used] = share[part[face[used]]] > .5
    if "strays" in spec:
        painted |= used & (chroma > spec["strays"])
    if spec.get("keep_red"):  # Lights, extinguishers and warning marks.
        painted &= ~(base[..., 0] > base[..., 1] * (1.55 if spec["keep_red"] is True else spec["keep_red"]))
    if "camo_parts" not in spec:
        line[~painted] = 1  # Tracks, tyres and textured metal already have their own detail.
    else:
        part = parts(p, tri)[face[used]]
        chosen, tone, lines = np.isin(part, spec["camo_parts"]), np.tile(np.array(METAL, np.float32), (len(part), 1)), line[used]
        if vehicle in FINISH:
            FINISH[vehicle](points[used], part, chosen, tone, lines)
        tone[np.isin(part, spec.get("lamps", []))] = LAMP
        painted[used], base[used], line[used] = chosen, tone, lines
    # Fill the gaps between islands so mipmaps never pick up the background.
    near = tuple(distance_transform_edt(~used, return_distances=False, return_indices=True))
    detail = np.ones((SIZE, SIZE), np.float32)
    if spec.get("detail"):
        light = base.mean(-1)[near]
        detail = 1 + (light / np.maximum(gaussian_filter(light, 40), 1) - 1) * spec["detail"]
    occlusion = np.asarray(Image.open(CACHE / f"{vehicle}_ao.png").convert("L").resize((SIZE, SIZE), Image.BILINEAR))
    occlusion = occlusion.astype(np.float32)[near] / 255
    np.savez(CACHE / f"{vehicle}_bake.npz", base=base[near].astype(np.uint8), points=points[near].astype(np.float16),
             painted=painted[near], used=used, shade=((.62 + .38 * occlusion) * line[near]).astype(np.float32),
             detail=detail.clip(.55, 1.4).astype(np.float32), face=face[near], line=line[near])

    # Rebuild the vertex arrays around the new UVs.
    keys = np.c_[tri.ravel(), (uv.reshape(-1, 2) * 1e6).round()].astype(np.int64)
    _, first, faces = np.unique(keys, axis=0, return_index=True, return_inverse=True)
    pick, faces = tri.ravel()[first], faces.reshape(-1, 3).astype("<i4")
    new_uv = uv.reshape(-1, 2)[first].astype("<f4")
    arrays = {k: a[k][pick] for k in ("p", "n", "u1", "u2", "u3", "ix", "w") if k in a}
    arrays.update(u0=new_uv, tri=faces)
    if "ta" in a:
        arrays["ta"] = tangents(arrays["p"], arrays["n"], new_uv, faces, dict(uv=old_uv, ta=a["ta"], tri=tri))
    write_mesh(CACHE / f"{vehicle}.mesh", data, arrays, f"lok_camo_{vehicle}_woodland.dds")
    return f"{vehicle}: {len(tri)} triangles, {len(pick)} vertices, {painted[used].mean():.0%} painted"


def field(points, seed, wavelength):
    """Smooth random 3D field built from plane waves, with finer waves on the edges."""
    rng = np.random.default_rng(seed)
    total = np.zeros(points.shape[:-1], np.float32)
    for length, weight in ((wavelength, 1), (wavelength / 2.3, .42), (wavelength / 5.5, .16)):
        for _ in range(32):
            k = rng.normal(size=3)
            k *= 2 * np.pi / length * rng.uniform(.75, 1.25) / np.linalg.norm(k)
            total += weight * np.cos(points @ k.astype(np.float32) + rng.uniform(0, 2 * np.pi))
    return total


def stripes(points, seed, wavelength, legs=False):
    """Zebra stripes across the longest axis, or rings around a mech's limbs. Waves of slightly different direction and
    length make them fork."""
    rng = np.random.default_rng(seed)
    size = np.ptp(points, axis=0)
    along = 1 if legs else int(size.argmax())
    side = 0 if along else 2
    across = np.abs(points[:, side] - (points[:, side].min() + size[side] / 2))
    place = points[:, along] + .55 * across  # Slants them towards the middle, so the front and rear get stripes too.
    if legs:  # Limbs spread outwards and down, so count both.
        middle = points.min(0) + size / 2
        place = points[:, 1] - np.hypot(points[:, 0] - middle[0], points[:, 2] - middle[2])
    others = [axis for axis in range(3) if axis != along]
    total = np.zeros(len(points), np.float32)
    for _ in range(28):
        k = 2 * np.pi / wavelength * rng.normal(1, .13)
        lean = k * rng.normal(0, .24, 2)
        total += np.cos(place * k + points[:, others] @ lean.astype(np.float32) + rng.uniform(0, 2 * np.pi))
    return total / np.sqrt(14)


def save_texture(pixels, path, scheme):
    image = Image.fromarray(pixels.clip(0, 255).round().astype(np.uint8))
    if scheme not in FULL_SIZE:
        image = image.resize((SMALL, SMALL), Image.BOX)
    image.save(path, compress_level=1)


def dazzle(points, seed, ground, grey, dark, legs, bands=DAZZLE_BANDS, panels=DAZZLE_PANELS, lean=.7):
    """Colours of a dazzle pattern. Points start at 0 and are x across, y up and z along.

    lean carries the bands over flat tops. Make it negative where the sides slope inwards, or the bands swell there."""
    rng, size = np.random.default_rng(seed), points.max(0)
    span = size.max()
    x, y, z = points[:, 0] - size[0] / 2, points[:, 1], points[:, 2]
    # The two sides get their joints at other places. Mechs are tall, so theirs run across the body.
    along = x + z * .6 if legs else z + np.sign(x) * span * .035
    along = along - along.min()
    length = along.max()
    widths = rng.uniform(.6, 1.5, max(4, round(length / span * panels)))
    ends = np.concatenate([[0], np.cumsum(widths) / widths.sum() * length])
    panel = np.clip(np.searchsorted(ends, along, "right") - 1, 0, len(widths) - 1)
    # The slope flips at every joint, gently in one panel and steeply in the next, so the bands zigzag without a gap.
    slope = np.array([(-1) ** (k // 2 + k) * (rng.uniform(.05, .22) if k % 2 else rng.uniform(.45, .8)) for k in range(len(widths))])
    start = np.concatenate([[0], np.cumsum(slope * np.diff(ends))])
    # Some panels start half a band later, which cuts the bands.
    cut = np.cumsum([0, *(rng.random(len(widths) - 1) < .3)]) * .5
    period = span / bands * (.7 if legs else 1)
    phase = (y + np.abs(x) * lean + start[panel] + slope[panel] * (along - ends[panel])) / period + cut[panel]
    edge = period / (span / SMALL * 1.5)  # Hard edges, only as soft as one pixel.
    band = np.clip((np.abs(phase % 1 - .5) - .25) * edge + .5, 0, 1)[:, None]
    light = np.where((panel % 2 == 0)[:, None], np.array(grey, np.float32), np.array(ground, np.float32))
    return light + (np.array(dark, np.float32) - light) * band


def lamps(scheme):
    """The lamp colour of a scheme, or None."""
    extra = (SCHEMES | PROPOSALS)[scheme][1]
    return extra.get("lamps") if isinstance(extra, dict) else None


def running_gear(vehicle):
    """Texture areas of tyres, wheels and tracks, found by the shape and place of the solid parts."""
    _, a = read_mesh(CACHE / f"{vehicle}.mesh")
    p, tri = a["p"], a["tri"]
    part, area = parts(p, tri), Image.new("1", (SIZE, SIZE))
    if vehicle.endswith("_mech"):
        return np.asarray(area)
    low, size = p.min(0), np.ptp(p, axis=0)
    boxes = [(q.min(0), q.max(0)) for q in (p[tri[part == k]].reshape(-1, 3) for k in range(part.max() + 1))]
    gear, wheels = [], {-1: [], 1: []}
    for k, (lo, hi) in enumerate(boxes):
        wide, tall, long = hi - lo
        beside = abs((lo[0] + hi[0]) / 2 - low[0] - size[0] / 2) > size[0] * .25
        track = beside and long > size[2] * .4 and lo[1] < low[1] + size[1] * .06 and wide < size[0] * .3 and tall < size[1] * .6
        # A wheel is a thick upright disc. Hatches lie flat, headlights are small and smoke launchers sit high.
        wheel, height = False, (lo[1] - low[1]) / size[1]
        seated = tall > size[2] * .04 and (height < .15 or height < .45 and tall > size[1] * .12)
        for across, thick in ((long, wide), (wide, long)):
            if seated and .85 < across / max(tall, 1e-6) < 1.18 and .12 * tall < thick < .8 * tall:
                q = p[tri[part == k]].reshape(-1, 3) - (lo + hi) / 2
                wheel |= np.hypot(q[:, 1], q[:, 2 if thick == wide else 0]).max() < .56 * max(tall, across)
        if track or wheel:
            spare = size * .01 + (np.array((tall * .2, 0, 0)) if wheel else 0)  # Hub caps stick out.
            gear.append((lo - spare, hi + spare))
        if wheel and beside:
            wheels[1 if lo[0] + hi[0] > 2 * low[0] + size[0] else -1].append((lo, hi))
    # Hubs, bolts and links inside those count too.
    chosen = [k for k, (lo, hi) in enumerate(boxes) if any((lo >= a).all() and (hi <= b).all() for a, b in gear)]
    moving = np.isin(part, chosen)
    # Tracks made of single links, or in one piece with the hull, run around a row of wheels
    # and past it at both ends.
    for row in wheels.values():
        if len({round((w[0][2] + w[1][2]) / size[2] * 20) for w in row}) > 3:  # A tyre and its rim are one wheel.
            lo, hi = np.min([w[0] for w in row], 0), np.max([w[1] for w in row], 0)
            spare = np.array(((row[0][1] - row[0][0])[0] * .55, size[1] * .12, size[2] * .2))
            moving |= ((p[tri] > lo - spare) & (p[tri] < hi + spare)).all((1, 2))
    draw = ImageDraw.Draw(area)
    for corners in a["u0"][tri[moving]]:
        draw.polygon([tuple(c) for c in (corners - np.floor(corners.min(0))) * SIZE], fill=1, outline=1)
    return binary_dilation(np.asarray(area), iterations=3)


def missiles(vehicle, store):
    """Texture areas of the missiles, and of the thin rings on them that may light up."""
    plain, ring = (np.zeros(store["used"].shape, bool) for _ in range(2))
    if vehicle in MISSILES:
        store_face, points = store["face"], store["points"].astype(np.float32)
        _, a = read_mesh(CACHE / f"{vehicle}.mesh")
        p, tri = a["p"], a["tri"]
        part = parts(p, tri)
        bodies, fins = MISSILES[vehicle]
        if bodies is None:  # Rockets and their launch tubes: long, and as wide as they are tall.
            sizes = [np.ptp(p[tri[part == k]].reshape(-1, 3), axis=0) for k in range(part.max() + 1)]
            fins = [k for k, (x, y, z) in enumerate(sizes) if abs(x - y) < .35 * x and 5 < z / max(x, 1e-6) < 20]
            bodies = ()
        plain = np.isin(part[store_face], [*bodies, *fins])
        for k in bodies:
            z = p[np.unique(tri[part == k])][:, 2]
            along = (points[..., 2] - z.min()) / np.ptp(z)
            ring |= (part[store_face] == k) & np.any([(along > lo) & (along < hi) for lo, hi in MISSILE_RINGS], axis=0)
    return plain & ~ring, ring


def light_up(image, store, colour, gear, vehicle):
    """Turn bare grey metal into lamps: an even light, paler away from the paint, with a soft glow on the paint beside it.

    Distances are measured on the model, not on the texture, so no seam or stripe shows.
    """
    old = store["base"].astype(np.float32)
    # Judge whole parts, not pixels, or textured metal lights up in patches.
    grey, light = np.ptp(gaussian_filter(old, (6, 6, 0)), axis=-1) <= 12, gaussian_filter(old.mean(-1), 10)
    plain, ring = missiles(vehicle, store)
    lamp = binary_opening(~store["painted"] & ~gear & ~plain & grey & (light > 40.5) & (light < 150), np.ones((3, 3))) | ring
    mask = gaussian_filter(lamp.astype(np.float32), 1.2)
    small = lambda x: x[::2, ::2]  # Half size is enough for smooth light.
    used, lit, points = small(store["used"]), small(lamp), small(store["points"]).astype(np.float32)
    span = np.ptp(points[used], axis=0).max()

    def distance(source, reach):
        """Distance to the nearest point of source, as a share of reach and at most 1."""
        out = np.ones(used.shape, np.float32)
        near = binary_dilation(used, iterations=4)
        if source.any():
            found = cKDTree(points[source]).query(points[near], distance_upper_bound=span * reach, workers=2)[0]
            out[near] = (found / (span * reach)).clip(0, 1)
        return out.repeat(2, 0).repeat(2, 1)

    base = np.array(colour, np.float32)
    inside = distance(used & ~lit, .03)
    inside = (inside * inside * (3 - 2 * inside))[..., None]
    tone = base * .9 + (255 - (255 - base) * .7 - base * .9) * inside
    # Just enough shading to keep the shape readable.
    form = gaussian_filter(store["shade"], 3).clip(.4, 1.1)
    tone *= (.72 + .28 * form)[..., None]
    # Mechs are full of lit joints right behind their armour, so theirs hardly spreads.
    halo = (1 - distance(used & lit, .004 if vehicle.endswith("_mech") else .013)) ** 2 * ~(lamp | gear)
    image = image + base * (halo * .4)[..., None]
    return image + (tone - image) * mask[..., None], mask


def olive_grain(image, points, painted, ground):
    # Sample in model space so the grain continues across UV seams.
    from scipy.ndimage import map_coordinates

    p = points[painted]
    if not len(p):
        return
    p = (p - p.min(0)) / max(np.ptp(p, axis=0).max(), 1e-8)
    rng = np.random.default_rng(42)

    def noise(freq):
        grid = rng.standard_normal((80, 80, 80), dtype='f')
        return map_coordinates(grid, p.T * freq, order=1, mode='grid-wrap')

    delta = (noise(95) * 4 + noise(315) * 6 + noise(24) * 2)[:, None]
    delta = delta + noise(120)[:, None] * [2, 0, -3]
    image[painted] *= 1 + delta / ground


def paint(vehicle, schemes):
    store = np.load(CACHE / f"{vehicle}_bake.npz")
    base, points, painted, used = (store[k] for k in ("base", "points", "painted", "used"))
    where = painted & binary_dilation(used, iterations=8)
    points = points.astype(np.float32)
    sample = points[where]
    span = np.ptp(points[used], axis=0).max()
    sample = sample - points[used].min(0)
    shift = zlib.crc32(vehicle.encode()) % 997
    inner = used[where]
    # Wheel hubs and hatches that were plain green follow the new base colour.
    old = base.astype(np.float32)
    green = ~painted & (old[..., 1] > old[..., 2] + 7) & (old[..., 1] >= old[..., 0] - 1) & (old.max(-1) < 150)
    level = (old[green].mean(-1) / 78).clip(.35, 1.1)[:, None]
    for scheme in schemes:
        ground, patches = (SCHEMES | PROPOSALS)[scheme]
        colour = np.tile(np.array(ground, np.float32), (len(sample), 1))
        extra = patches if isinstance(patches, dict) else {}
        striped, legs = "stripes" in extra, vehicle.endswith("_mech")
        width = span / STRIPES_PER_LENGTH / (1.7 if legs else FINER_STRIPES.get(vehicle, 1))
        for tone, share, seed in [extra["stripes"]] if striped else extra.get("patches", ()) if extra else patches:
            value = stripes(sample, seed + shift, width, legs) if striped else field(sample, seed + shift, span / PATCHES_PER_LENGTH / VEHICLES[vehicle].get("finer_patches", 1))
            blend = np.clip((value - np.quantile(value[inner], 1 - share)) / (.12 if striped else .35) + .5, 0, 1)[:, None]
            colour += (np.array(tone, np.float32) - colour) * blend
        if "dazzle" in extra:
            grey, dark, seed = extra["dazzle"]
            colour = dazzle(sample.clip(0), seed + shift, ground, grey, dark, legs, **VEHICLES[vehicle].get("dazzle", {}))
        image = base.astype(np.float32)
        image[green] = np.array(ground, np.float32) * .78 * level
        image[where] = colour * store["detail"][where][:, None]
        if "finish" in VEHICLES[vehicle]:
            VEHICLES[vehicle]["finish"](image, store, scheme)
        image *= store["shade"][..., None]
        if scheme == "4bo":
            olive_grain(image, points, painted, ground)
        if "lamps" in extra:
            image, mask = light_up(image, store, extra["lamps"], running_gear(vehicle), vehicle)
            save_texture(mask * 255, CACHE / f"{vehicle}_{scheme}_glow.png", scheme)
        save_texture(image, CACHE / f"{vehicle}_{scheme}.png", scheme)
    return vehicle


def icon(vehicle, scheme):
    """Fit the render into the current icon's vehicle area and keep its tier numeral."""
    spec = VEHICLES[vehicle]
    render = Image.open(CACHE / f"{vehicle}_{scheme}_icon.png").convert("RGBA")
    # Fit the vehicle itself. Thin antennas may run past the frame.
    body = np.asarray(render)[..., 3] > 128
    if not spec.get("fit_thin"):  # Rotor blades count as part of a helicopter.
        body = binary_opening(body, np.ones((9, 9)))
    rows, cols = np.nonzero(body.any(1))[0], np.nonzero(body.any(0))[0]
    margin = min(rows[0], 60)
    render = render.crop((cols[0], rows[0] - margin, cols[-1] + 1, rows[-1] + 1))
    results = {}
    for tier in spec.get("tiers", [1, 2, 3, 4]) if "icon" in spec else [None]:
        if "icon" in spec:
            old = np.asarray(Image.open(ROOT / spec.get("icons", {}).get(tier, spec["icon"]).format(tier)).convert("RGBA")).copy()
            if "frame" in spec:  # Another shape than the vehicle of that icon, so it gets its own area beside the numeral.
                left, right, top, bottom = spec["frame"]
                old[..., 3] = 0
                old[top:bottom, left:right, 3] = 255
        else:
            # frame is the left, right, top and bottom of the area to fill.
            left, right, top, bottom = spec.get("frame", (40, 104, 2, 54))
            old = np.zeros((*spec.get("size", (56, 144)), 4), np.uint8)
            old[top:bottom, left:right, 3] = 255
        # smooth draws at several times the size and shrinks the result, so thin slanted parts stay unbroken.
        k = spec.get("smooth", 1)
        old = old.repeat(k, 0).repeat(k, 1)
        height, width = old.shape[:2]
        body = old[..., 3] > 40
        if tier:
            body[34:, 108:] = False
        rows, cols = np.nonzero(body.any(1))[0], np.nonzero(body.any(0))[0]
        top, bottom, left, right = max(rows[0], 1) + 2, min(rows[-1] - 1, height - 4), cols[0] + 2, cols[-1] - 1
        scale = min((right - left) / render.width, (bottom - top) / (render.height - margin))
        w, h = max(1, round(render.width * scale)), max(1, round(render.height * scale))
        small = render.convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")
        rgb = np.asarray(small.convert("RGB").filter(ImageFilter.UnsharpMask(.8 * k, 60, 0))).astype(float)
        rgb = np.clip((rgb - 92) * 1.14 + 86, 6, 250)
        x, y = left + (right - left - w) // 2, bottom - h
        hidden = max(0, 2 - y)
        small, rgb, h, y = small.crop((0, hidden, w, h)), rgb[hidden:], h - hidden, y + hidden
        alpha, colour = np.zeros((height, width)), np.zeros((height, width, 3))
        alpha[y:y + h, x:x + w] = np.asarray(small)[..., 3] / 255
        colour[y:y + h, x:x + w] = rgb
        solid = alpha > .35
        # A full dark outline with a softened outer pixel, then a soft shadow down and right.
        line = np.maximum(binary_dilation(solid, np.ones((2 * k + 1,) * 2)), binary_dilation(solid, iterations=2 * k) * .7)
        shadow = np.zeros_like(alpha)
        shadow[2 * k:, k:] = binary_dilation(solid, np.ones((2 * k + 1,) * 2))[:-2 * k, :-k]
        shadow = (gaussian_filter(shadow, 1.5 * k) * .5).clip(0, 1)
        line = line + shadow * (1 - line)
        total = alpha + line * (1 - alpha)
        mixed = (colour * alpha[..., None] + np.array([14, 15, 12]) * (line * (1 - alpha))[..., None]) / np.maximum(total, 1e-6)[..., None]
        image = Image.fromarray(np.dstack([mixed, total * 255]).round().astype(np.uint8))
        if k > 1:
            image = image.convert("RGBa").reduce(k).convert("RGBA")
        if tier:
            numeral = Image.open(ROOT / TECH / f"mechanized_equipment_{tier}.dds").convert("RGBA").crop((109, 34, 144, 56))
            image.alpha_composite(numeral, (109, 34))
        results[tier] = image
    return results


def sheet(vehicles, schemes):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    # A selection gets its own file, so it never replaces the full sheets.
    name = "proposal" if schemes == list(SCHEMES) else "proposal_" + "_".join(schemes)
    glowing = [s for s in schemes if lamps(s)]
    cell, row = 480, 420
    for page in range(0, len(vehicles), 5):
        group = vehicles[page:page + 5]
        image = Image.new("RGB", (cell * (len(schemes) + len(glowing)), 34 + row * len(group)), (102, 102, 68))
        draw = ImageDraw.Draw(image)
        for c, scheme in enumerate(glowing, len(schemes)):
            draw.text((c * cell + 12, 10), scheme.upper() + " AT NIGHT", fill="white", font_size=18)
            for r, vehicle in enumerate(group):
                image.paste(Image.open(CACHE / f"{vehicle}_{scheme}_night.png").convert("RGB"), (c * cell, 34 + r * row))
        for c, scheme in enumerate(schemes):
            draw.text((c * cell + 12, 10), scheme.upper(), fill="white", font_size=18)
        for r, vehicle in enumerate(group):
            for c, scheme in enumerate(schemes):
                x, y = c * cell, 34 + r * row
                image.paste(Image.open(CACHE / f"{vehicle}_{scheme}_view.png").convert("RGB"), (x, y))
                small = next(iter(icon(vehicle, scheme).values()))
                big = small.resize((small.width * 3 // 2, small.height * 3 // 2), Image.LANCZOS)
                image.paste(small, (x + 30, y + 320 + (96 - small.height) // 2), small)
                image.paste(big, (x + 210, y + 316 + (100 - big.height) // 2), big)
            draw.text((10, 34 + r * row + 8), VEHICLES[vehicle]["label"], fill=(20, 24, 30), font_size=18)
        path = OUTPUT / f"{name}_{page // 5 + 1}.png"
        image.save(path)
        print("Wrote", path)


def glow_normal(vehicle, scheme, target):
    """A flat normal map like fleet_normal.dds, with the lamps in the blue channel."""
    mask = Image.open(CACHE / f"{vehicle}_{scheme}_glow.png").convert("L").resize((GLOW, GLOW), Image.BOX)
    flat = Image.new("L", mask.size, 128)
    plain = target.with_suffix(".png")
    Image.merge("RGBA", (flat, flat, mask, flat)).save(plain)
    subprocess.run(["magick", str(plain), "-define", "dds:compression=dxt5", "-define", "dds:mipmaps=9", str(target)], check=True)
    plain.unlink()


def export_mesh(vehicle, target):
    source = CACHE / f"{vehicle}.mesh"
    if vehicle in ("light_tank", "medium_spg", "em_spg"):
        from vehicle_armour import repair

        data, arrays = read_mesh(source)
        repair(arrays, parts(arrays["p"], arrays["tri"]), vehicle)
        write_mesh(target, data, arrays, f"lok_camo_{vehicle}_woodland.dds")
    else:
        target.write_bytes(source.read_bytes())


def export(vehicles, dest, schemes=None):
    dest.mkdir(parents=True, exist_ok=True)
    for vehicle in vehicles:
        export_mesh(vehicle, dest / f"lok_camo_{vehicle}.mesh")
        for scheme in schemes or SCHEMES:
            if lamps(scheme):
                glow_normal(vehicle, scheme, dest / f"lok_camo_{vehicle}_{scheme}_normal.dds")
            name = dest / f"lok_camo_{vehicle}_{scheme}.dds"
            subprocess.run(["magick", str(CACHE / f"{vehicle}_{scheme}.png"), "-alpha", "off", "-define", "dds:compression=dxt1",
                            "-define", f"dds:mipmaps={11 if scheme in FULL_SIZE else 10}", str(name)], check=True)
            for tier, image in icon(vehicle, scheme).items():
                target = dest / f"lok_camo_{vehicle}{'_' + str(tier) if tier else ''}_{scheme}_icon.dds"
                image.save(target)
    print("Exported", len(vehicles), "vehicles to", dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stages", nargs="+", choices=["all", "prepare", "paint", "render", "sheet", "export"])
    parser.add_argument("--only", nargs="+", choices=list(VEHICLES), default=list(VEHICLES))
    parser.add_argument("--schemes", nargs="+", choices=list(SCHEMES | PROPOSALS), default=list(SCHEMES), help="limit paint, render and sheet")
    parser.add_argument("--dest", type=Path)
    args = parser.parse_args()
    stages = {"prepare", "paint", "render", "sheet"} if "all" in args.stages else set(args.stages)
    CACHE.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(WORKERS) as pool:
        if "prepare" in stages:
            list(pool.map(split, args.only))
            blender("unwrap", args.only)
            for line in pool.map(bake, args.only):
                print(line, flush=True)
        if "paint" in stages:
            list(pool.map(paint, args.only, [args.schemes] * len(args.only)))
    if "render" in stages:
        jobs = {v: dict(mesh=str(CACHE / f"{v}.mesh"), view=VEHICLES[v].get("view", SIDE),
                        idle=str(UNITS / f"{VEHICLES[v]['idle']}.anim") if "idle" in VEHICLES[v] else None) for v in args.only}
        blender("render", jobs, schemes=args.schemes)
    if "sheet" in stages:
        sheet(args.only, args.schemes)
    if "export" in stages:
        if not args.dest:
            parser.error("export needs --dest")
        export(args.only, args.dest, args.schemes)


if __name__ == "__main__":
    main()
