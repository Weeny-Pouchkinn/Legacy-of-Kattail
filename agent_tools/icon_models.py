"""Downloaded models for the designer icons, as plain triangles.

    python agent_tools/icon_models.py [NAME ...]    how each model looks as an icon, in agent_tools/output/icon_models

The GLB files are in agent_tools/data (see MODELS), all CC BY 4.0 and credited in CREDITS.txt. solid(name) returns a model scaled to a
length of 4, its middle at 0 and its foot at y = 0, with x sideways, y up and z towards the muzzle.
"""
from concurrent.futures import ProcessPoolExecutor
import json
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

import module_icons as M

P = M.P
DATA = P.ROOT / "agent_tools/data"
CACHE = P.ROOT / "agent_tools/cache/icon_models"
OUTPUT = P.ROOT / "agent_tools/output/icon_models"
# Name: file, turn about the vertical axis that points it to +z.
MODELS = {
    "deck_gun": ("mark-45_mod4_5_inch_naval_gun", 180),
    "oto_76": ("76mm_oto-melara_gun", 180),
    "hpj_26": ("hpj_26_76mm_naval_gun", 0),
    "ak_130": ("naval_artillery_ak-130", 180),
    "heavy_turret": ("u.s._mark_1516_19-inch_45_caliber_turret", 90),
    "cruiser_turret": ("russian_203mm_turret", 0),
    "quad_turret": ("tourelle_quadruple_de_380", 0),
    "railgun_turret": ("rail_gun_turret", -90),
    "phalanx": ("phalanx_ciws", 0),
    "searam": ("searam_ship_defense_system", 0),
    "type_1130": ("type_1130_aa", 0),
    "type_730": ("type-730_ciws", 0),
    "laser_turret": ("laser_turret", 0),
    "vls_deck": ("silver_vls_for_3d_printing_172_scale", -90),
    "vls_open": ("vertical_launch_system_missile_canisters", 0),
    "torpedo_deck": ("torpedo_tube", 90),
    "asw_rockets": ("type_87_anti_submarine_rocket_low_poly", 0),
    "rbu_6000": ("rbu_anti-submarine_rocket_launcher", 0),
    "sea_mine": ("sea_mine", 0),
    "electric_motor": ("electric_motor", 0),
    "hexacopter": ("skyvision_3d_next-gen_aerial_precision", 0),
    "propeller": ("submarine_propeller", 0),
    "ka_25": ("ka25", 90),
    "dive_ld": ("anduril_dive-ld_auv", -90),
    "reactor_vessel": ("vessel_reactor", 0),
    "control_console": ("low_poly_control_console", 0),
    "pressure_tank": ("propane_tank", 0),
    "hetzer": ("jagdpanzer_38t_hetzer", -90),
    "stug_iv": ("stug_iv", 0),
    "su_100": ("su-100_samokhodnaya_ustanovka-100", 0),
    "sentinel": ("anmpq-64_sentinel_radar_hmmwv__trailer", 180),
    "satcom": ("satellite_comms", 0),
    "v8": ("v8_engine", 0),
    "turbofan": ("turbine__turbofan_engine__jet_engine", -90),
    "turbo": ("turbocharger", 0),
    "m2": ("m2_browning_machine_gun", 90),
    "gatling": ("gatling_gun", 0),
    "m1_howitzer": ("german_35.5cm_m1_super_heavy_howitzer", 0),
    "apfsds": ("m829a2_apfsds", 90),
    "spike": ("spike_lr2_anti-tank_anti-personnel_rocket", 180),
    "terminal": ("ericsson_military_control_terminal", -90),
    "kontakt": ("explosive_reactive_armour_era_kontakt-1", 0),
    "vault": ("bank_vault__armored_door__low_poly", 180),
    "bogie": ("vintage_train_bogie.", 0),
    "gyro": ("magical_gyroscope", 90),
    "p_18": ("p-18_terek_radar_spoon_rest_d_on_ural-4320", 0),
    "radial": ("radial_engine", 90),
    "aim_9l": ("aim-9l_sidewinder", 0),
    "aim_120": ("game_ready_low_poly_aim-120", -90),
    "iris_t": ("iris-t_air-to-air_missile_with_rail_launcher", 180),
    "gbu_12": ("gbu-12_paveway_ii_laser-guided_bomb", 180),
    "agm_130": ("agm-130_powered_glide_bomb_-_low_poly", 180),
    "harpoon": ("rgm-84_harpoon_simple", 90),
    "lm_328": ("lm-328_flying_boat", 90),
    "zvezda": ("spaceship_pak_da_k_tu-1600_zvezda", -90),
    "field_radio": ("er-315_military_radio__game_ready", 0),
    "hawk": ("hawk/mim-23-hawk", 0),
    "hmmwv": ("hmmwv/hmmwv", 0),
    "superheavy": ("atomic_tank/automated_superheavy_tank", 0),
    "naval150": ("../model_sources/riesigerkatzenpanzer/glb/150_mm55_sk_c28__dop._l._c34", 90),
}
KIND = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}


def matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    m = np.eye(4)
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    m[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                 [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    m[:3, :3] *= node.get("scale", (1, 1, 1))
    m[:3, 3] = node.get("translation", (0, 0, 0))
    return m


def read(path):
    """Triangles in the scene's axes, and for each the number of its part. Parts are named after node and material."""
    raw = path.read_bytes()
    size = struct.unpack("<I", raw[12:16])[0]
    doc, blob = json.loads(raw[20:20 + size]), raw[28 + size:]
    assert not {"KHR_draco_mesh_compression", "EXT_meshopt_compression"} & set(doc.get("extensionsRequired", [])), path.name

    def values(i):
        a = doc["accessors"][i]
        view, wide, kind = doc["bufferViews"][a["bufferView"]], {"SCALAR": 1, "VEC3": 3}[a["type"]], np.dtype(KIND[a["componentType"]])
        start, step = view.get("byteOffset", 0) + a.get("byteOffset", 0), view.get("byteStride") or wide * kind.itemsize
        return np.ndarray((a["count"], wide), kind, blob, start, (step, kind.itemsize)).copy()

    tris, parts, names = [], [], []

    def walk(i, above):
        node = doc["nodes"][i]
        here = above @ matrix(node)
        if "mesh" in node:
            for prim in doc["meshes"][node["mesh"]]["primitives"]:
                if prim.get("mode", 4) != 4:
                    continue
                p = values(prim["attributes"]["POSITION"]).astype(float) @ here[:3, :3].T + here[:3, 3]
                index = values(prim["indices"])[:, 0] if "indices" in prim else np.arange(len(p))
                tri = p[index[:len(index) // 3 * 3].astype(int).reshape(-1, 3)]
                names.append(f"{node.get('name', i)}/{doc['materials'][prim['material']].get('name', '') if 'material' in prim else ''}")
                tris.append(tri)
                parts.append(np.full(len(tri), len(names) - 1))
        for k in node.get("children", []):
            walk(k, here)

    for i in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        walk(i, np.eye(4))
    return np.concatenate(tris), np.concatenate(parts), names


def load(name):
    """The model. Heavy ones get their points merged in small cells, as an icon shows no more and they draw much faster."""
    kept = CACHE / f"{name}.npz"
    path = DATA / f"{MODELS[name][0]}.glb"
    if not kept.exists() or kept.stat().st_mtime < path.stat().st_mtime:
        tri, part, names = read(path)
        size = np.ptp(tri.reshape(-1, 3), axis=0).max()
        if len(tri) > 6e4:
            points = tri.reshape(-1, 3)
            cell = np.unique(np.floor(points / size * (110 if len(tri) > 1e6 else 300)).astype(int), axis=0, return_inverse=True)[1].reshape(-1)
            count = np.bincount(cell)
            points = np.stack([np.bincount(cell, points[:, k]) / count for k in range(3)], -1)  # The middle of each cell's points stays on the surface.
            corner = cell.reshape(-1, 3)
            keep = np.unique(np.sort(corner, 1), axis=0, return_index=True)[1]
            keep = keep[(corner[keep] != np.roll(corner[keep], 1, 1)).all(1)]
            tri, part = points[corner[keep]], part[keep]
        CACHE.mkdir(parents=True, exist_ok=True)
        draft = CACHE / f"{name}_{os.getpid()}.npz"  # Several workers may read the same model at once.
        np.savez_compressed(draft, tri=tri.astype(np.float32), part=part, names=np.array(names))
        try:
            os.replace(draft, kept)
        except PermissionError:  # Another worker has the finished file open.
            draft.unlink()
    d = np.load(kept)
    return d["tri"].astype(float), d["part"], [str(n) for n in d["names"]]


def pieces(name, *groups, drop=(), length=4.):
    """The rest of the model, then one shape for each group of parts. Groups and drop hold part numbers or pieces of part names.

    All stay in place together. The rest stands on y = 0 with its middle at 0.
    """
    tri, part, names = load(name)
    a = np.radians(MODELS[name][1])
    c, s = np.cos(a), np.sin(a)
    tri = np.stack([tri[..., 0] * c + tri[..., 2] * s, tri[..., 1], tri[..., 2] * c - tri[..., 0] * s], -1)
    tri = tri * (length / np.ptp(tri, axis=(0, 1)).max())
    picks = [np.isin(part, [i for i, n in enumerate(names) if any(k == i if isinstance(k, int) else k in n for k in group)]) for group in (drop, *groups)]
    rest = tri[~np.any(picks, 0)]
    lo, hi = rest.min((0, 1)), rest.max((0, 1))
    zero = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
    return [rest - zero] + [tri[p] - zero for p in picks[1:]]


def solid(name, drop=(), length=4.):
    return pieces(name, drop=drop, length=length)[0]


def raised(shape, degrees, pivot):
    """Turn a gun up about its trunnion at (y, z)."""
    at = np.array([0, *pivot], float)
    return P.B.moved(shape - at, turn=(-degrees, 0, 0)) + at


def look(name):
    tri = solid(name)
    page = Image.new("RGB", (3 * 170, 150), (62, 66, 58))
    for i, view in enumerate(((-35, 18), (-90, 5), (0, 5))):
        icon = M.draw(tri, view, (5, 5, 160, 120), (165, 125))
        page.paste(icon, (i * 170, 22), icon)
    ImageDraw.Draw(page).text((4, 4), f"{name}  {len(tri):,} faces, {len(load(name)[2])} parts, {np.ptp(tri, axis=(0, 1)).round(1)}", fill="white", font_size=13)
    return name, page


def main():
    names = sys.argv[1:] or list(MODELS)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        pages = list(pool.map(look, names))
    for start in range(0, len(pages), 15):
        some = pages[start:start + 15]
        sheet = Image.new("RGB", (3 * 515, 5 * 155))
        for i, (_, page) in enumerate(some):
            sheet.paste(page, (i % 3 * 515, i // 3 * 155))
        sheet.save(OUTPUT / f"look_{start // 15 + 1}.png")
    print("Drew", len(pages))


if __name__ == "__main__":
    main()
