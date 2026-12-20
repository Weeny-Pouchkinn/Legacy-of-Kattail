"""Read native sources and write proposal artifacts beside this file only.

Run from any directory: python -B path/to/generate_previews.py
No native map, history, localisation or game-script file is ever written.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation, find_objects, label as connected_label
from scipy.spatial import cKDTree

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT / "legacy_of_kattail_painter/painter_data"))
from model import child, parse, read_text, scalar, walk

WIDTH, HEIGHT = 4096, 3072
MOON_W, MOON_H = 1472, 736
SPACE_BOTTOM = 888
MUNO_X, XENON_X = 64, 2560
VOID_X, VOID_W = 1664, 768
BAR_W = 128
MON_REFERENCE_SCALE = 1.5
MON_AREA_MULTIPLIER = 2.0
MON_SOURCE_SCALE = MON_REFERENCE_SCALE * math.sqrt(MON_AREA_MULTIPLIER)
MIN_FRAGMENT_PIXELS = 64
FONT_FILE = Path(os.environ.get("WINDIR", "")) / "Fonts/arial.ttf"


def font(size):
    return ImageFont.truetype(str(FONT_FILE), size) if FONT_FILE.exists() else ImageFont.load_default()


def write_json(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def label(draw, xy, text, size=24, color="white"):
    draw.text(xy, text, font=font(size), fill=color, stroke_width=1, stroke_fill="black")


def sphere(lon, lat):
    return np.stack((np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)), axis=-1)


def warped_sphere_queries(seed):
    """Smooth, periodic sphere-domain warping gives borders several scales of bends."""
    rng = np.random.default_rng(seed)
    waves = []
    for frequency, amplitude in [(10, .035), (25, .013), (60, .004), (115, .0015)]:
        directions = rng.normal(size=(5, 3))
        directions /= np.linalg.norm(directions, axis=1)[:, None]
        waves.append((directions * frequency, rng.uniform(-math.pi, math.pi, 5),
                      rng.normal(size=(5, 3)) / math.sqrt(5), amplitude))
    lon = ((np.arange(MOON_W) + .5) / MOON_W * 2 - 1) * math.pi
    result = np.empty((MOON_H, MOON_W, 3))
    for start in range(0, MOON_H, 64):
        stop = min(start + 64, MOON_H)
        lat = (.5 - (np.arange(start, stop) + .5) / MOON_H) * math.pi
        xx, yy = np.meshgrid(lon, lat)
        points = sphere(xx, yy).reshape(-1, 3)
        displacement = np.zeros_like(points)
        for vectors, phases, weights, amplitude in waves:
            displacement += (np.sin(points @ vectors.T + phases) @ weights) * amplitude
        displacement -= np.sum(displacement * points, axis=1)[:, None] * points
        bent = points + displacement
        bent /= np.linalg.norm(bent, axis=1)[:, None]
        result[start:stop] = bent.reshape(stop - start, MOON_W, 3)
    return result


def native_mon_stamp(native_ids, province_ids, scale):
    """Uniformly resample the original four MON provinces, retaining their topology."""
    yy, xx = np.where(np.isin(native_ids, province_ids))
    origin = np.array([(xx.min() + xx.max()) / 2, (yy.min() + yy.max()) / 2])
    sy = np.rint((np.arange(MOON_H) - (MOON_H - 1) / 2) / scale + origin[1]).astype(int)
    sx = np.rint((np.arange(MOON_W) - (MOON_W - 1) / 2) / scale + origin[0]).astype(int)
    sampled = native_ids[np.clip(sy, 0, HEIGHT - 1)[:, None], np.clip(sx, 0, WIDTH - 1)[None, :]]
    stamp = np.zeros((MOON_H, MOON_W), dtype=np.int32)
    for index, province_id in enumerate(province_ids, start=1):
        stamp[sampled == province_id] = index
    return stamp, origin


def absorb_tiny_fragments(raw, protected_count):
    """Absorb small raster/seam scraps before allocating the fixed province IDs."""
    for site, bounds in enumerate(find_objects(raw), start=1):
        if bounds is None or site <= protected_count:
            continue
        # A one-pixel margin provides neighbouring cells for the border count.
        region = (slice(max(0, bounds[0].start - 1), min(MOON_H, bounds[0].stop + 1)),
                  slice(max(0, bounds[1].start - 1), min(MOON_W, bounds[1].stop + 1)))
        tile = raw[region]
        pieces, count = connected_label(tile == site)
        sizes = np.bincount(pieces.ravel())
        for component in range(1, count + 1):
            if sizes[component] >= MIN_FRAGMENT_PIXELS:
                continue
            mask = pieces == component
            border = tile[binary_dilation(mask) & ~mask]
            choices, lengths = np.unique(border[border > protected_count], return_counts=True)
            if len(choices):
                tile[mask] = choices[np.argmax(lengths)]


def province_mesh(province_ids, special_ids, native_ids, special_centres, seed):
    """Project spherical cells, splitting meridian fragments into separate IDs.

    A wrapped cell may have two disconnected pieces on the rectangular raster.
    Those pieces need distinct engine province IDs joined by an explicit bypass.
    Reserve enough IDs for these fragments while keeping the exact total count.
    """
    count = len(province_ids)
    attempts = []
    best_components = None
    queries = warped_sphere_queries(seed)
    mon_stamp = np.zeros((MOON_H, MOON_W), dtype=np.int32)
    if special_ids:
        # Resample the actual MON raster: a central disk and three annular sectors.
        mon_stamp, origin = native_mon_stamp(native_ids, special_ids[:4], MON_SOURCE_SCALE)
    for base_count in sorted(range(count - 28, count + 1), key=lambda n: abs(n - (count - 14))):
        k = np.arange(base_count, dtype=float)
        lat = np.arcsin(1 - 2 * (k + .5) / base_count)
        seed_lon = (k * math.pi * (3 - math.sqrt(5)) + math.pi) % (2 * math.pi) - math.pi
        seeds = sphere(seed_lon, lat)
        # Jitter breaks the conspicuous diagonal rows of a pure Fibonacci lattice.
        rng = np.random.default_rng(seed + base_count)
        jitter = rng.normal(size=seeds.shape)
        jitter -= np.sum(jitter * seeds, axis=1)[:, None] * seeds
        seeds += .075 * jitter
        seeds /= np.linalg.norm(seeds, axis=1)[:, None]
        if special_ids:
            # The first four labels are stamped from MON, not Voronoi quarters.
            special_lon, special_lat = [0.] * 4, [0.] * 4
            for province_id in special_ids[4:]:
                dx, dy = np.asarray(special_centres[province_id]) - origin
                angle = math.atan2(-dy, dx)
                special_lon.append(.28 * math.cos(angle))
                special_lat.append(.28 * math.sin(angle))
            remove = np.argsort(seeds[:, 0])[-len(special_ids):]
            seeds = np.concatenate((sphere(np.array(special_lon), np.array(special_lat)), np.delete(seeds, remove, axis=0)))
        first_site = 4 if special_ids else 0
        tree = cKDTree(seeds[first_site:])
        raw = tree.query(queries.reshape(-1, 3))[1].reshape(MOON_H, MOON_W) + 1 + first_site
        if special_ids:
            raw[mon_stamp > 0] = mon_stamp[mon_stamp > 0]
        absorb_tiny_fragments(raw, 4 if special_ids else 0)
        components = []
        for seed_index, bounds in enumerate(find_objects(raw)):
            if bounds is None:
                continue
            local, pieces = connected_label(raw[bounds] == seed_index + 1)
            if seed_index < len(special_ids) and pieces != 1:
                attempts.append((base_count, "special_components", seed_index, pieces))
                break
            for component in range(1, pieces + 1):
                components.append((seed_index, bounds, local == component))
        else:
            attempts.append((base_count, "total_components", len(components)))
            if len(components) <= count and (best_components is None or len(components) > len(best_components)):
                best_components = components
            if len(components) in {count, count - 1}:
                break
    if best_components is None:
        raise ValueError(f"Could not obtain the exact province count after meridian splitting: {attempts}")
    components = best_components
    # A jagged seam can add or remove several fragments at once. If it skips the
    # exact budget, bisect a large interior cell through the same warped domain.
    while len(components) < count:
        candidates = sorted(range(len(components)), key=lambda i: -int(components[i][2].sum()))
        for index in candidates:
            site, bounds, mask = components[index]
            if site < len(special_ids) or bounds[0].start < 20 or bounds[0].stop > MOON_H - 20 or bounds[1].start == 0 or bounds[1].stop == MOON_W:
                continue
            points = queries[bounds][mask]
            _, axes = np.linalg.eigh(np.cov(points.T))
            for axis in axes.T[::-1]:
                projection = queries[bounds] @ axis
                split = projection < np.median(points @ axis)
                left, right = mask & split, mask & ~split
                if connected_label(left)[1] == 1 and connected_label(right)[1] == 1:
                    components[index:index + 1] = [(site, bounds, left), (site, bounds, right)]
                    break
            else:
                continue
            break
        else:
            raise ValueError("No connected interior cell could be split to meet the exact budget")
    remaining = iter(i for i in province_ids if i not in special_ids)
    mesh = np.empty((MOON_H, MOON_W), dtype=np.int32)
    for seed_index, bounds, mask in components:
        province_id = special_ids[seed_index] if seed_index < len(special_ids) else next(remaining)
        mesh[bounds][mask] = province_id
    # Pixel ties at multi-cell vertices must not create an engine-invalid X.
    repaired = 0
    for _ in range(20):
        a, b, c, d = mesh[:-1, :-1], mesh[:-1, 1:], mesh[1:, :-1], mesh[1:, 1:]
        cross = (a != b) & (a != c) & (a != d) & (b != c) & (b != d) & (c != d)
        ys, xs = np.where(cross)
        if not len(xs):
            break
        for y, x in zip(ys, xs):
            mesh[y + 1, x + 1] = mesh[y, x + 1]
        repaired += len(xs)
    assert set(map(int, np.unique(mesh))) == set(province_ids)
    assert not np.any(cross)
    for province_id, bounds in enumerate(find_objects(mesh)):
        if bounds is not None:
            assert connected_label(mesh[bounds] == province_id + 1)[1] == 1
            assert int((mesh[bounds] == province_id + 1).sum()) >= MIN_FRAGMENT_PIXELS
    if special_ids:
        # The circular state must touch only the three original MON sectors.
        core_id = int(native_ids[round(origin[1]), round(origin[0])])
        assert core_id in special_ids[:4]
        neighbours = set()
        for aa, bb in [(mesh[:, :-1], mesh[:, 1:]), (mesh[:-1], mesh[1:])]:
            neighbours.update(map(int, np.unique(bb[(aa == core_id) & (bb != core_id)])))
            neighbours.update(map(int, np.unique(aa[(bb == core_id) & (aa != core_id)])))
        assert neighbours == set(special_ids[:4]) - {core_id}
        for index, province_id in enumerate(special_ids[:4], start=1):
            assert np.array_equal(mesh == province_id, mon_stamp == index)
    pairs = sorted({tuple(map(int, pair)) for pair in zip(mesh[:, 0], mesh[:, -1]) if pair[0] != pair[1]})
    return mesh, pairs, repaired


def main():
    definitions = ROOT / "map/definition.csv"
    if (OUT / "audit.json").exists():
        frozen = json.loads((OUT / "audit.json").read_text(encoding="utf-8"))
        for relative, expected in frozen.get("source_sha256", {}).items():
            if hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() != expected:
                raise RuntimeError("Native inputs changed after this proposal; do not overwrite its approved previews: " + relative)
    rows = {int(f[0]): f for line in definitions.read_text(encoding="utf-8-sig").splitlines() if (f := line.split(";"))[0].isdigit()}
    colors = {i: tuple(map(int, row[1:4])) for i, row in rows.items()}
    native = Image.open(ROOT / "map/provinces.bmp").convert("RGB")
    assert native.size == (WIDTH, HEIGHT)
    rgb = np.asarray(native, dtype=np.uint32)
    lookup = np.zeros(1 << 24, dtype=np.int32)
    for i, (r, g, b) in colors.items():
        lookup[(r << 16) | (g << 8) | b] = i
    ids = lookup[(rgb[:, :, 0] << 16) | (rgb[:, :, 1] << 8) | rgb[:, :, 2]]
    source_boxes = find_objects(ids)
    pool = sorted(i for i, r in rows.items() if r[4] == "land" and ((int(r[7]) >= 13 and int(r[7]) != 15) or r[6] in {"muno", "xenon", "merries"}))
    top_land = {int(i) for i in np.unique(ids[:SPACE_BOTTOM]) if rows[int(i)][4] == "land"}
    dividers = {i for i in top_land if rows[i][6] == "meogartha"}
    assert set(pool) == top_land - dividers
    assert len(pool) == 419
    source_states, membership = [], {}
    for path in sorted((ROOT / "history/states").glob("*.txt")):
        text = read_text(path)
        state = child(parse(text), "state")
        provinces = [int(n.key) for n in child(state.children, "provinces").children]
        history = child(state.children, "history")
        if not set(provinces) & set(pool):
            continue
        assert set(provinces) <= set(pool)
        entry = {"id": int(scalar(text, state.children, "id")), "path": path.relative_to(ROOT).as_posix(), "owner": scalar(text, history.children, "owner"), "provinces": provinces,
                 "flags": [text[n.start:n.end] for _, n in walk(state.children) if "flag" in n.key],
                 "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        source_states.append(entry)
        for i in provinces:
            assert i not in membership
            membership[i] = entry
    assert set(membership) == set(pool)
    old_muno = [i for i in pool if rows[i][6] == "muno"]
    old_xenon = [i for i in pool if rows[i][6] == "xenon"]
    muno = list(old_muno)
    xenon = list(old_xenon)
    # Keep every old source-state group on a single moon, including four-ID states.
    for state in sorted(source_states, key=lambda s: min(s["provinces"])):
        group = state["provinces"]
        if set(group) & set(old_muno + old_xenon):
            continue
        if len(muno) + len(group) <= 210:
            muno.extend(group)
        else:
            xenon.extend(group)
    assert len(muno) == 210 and len(xenon) == 209
    assert not set(muno) & set(xenon) and set(muno + xenon) == set(pool)
    moon_by_province = {i: name for name, group in [("Muno", muno), ("Xenon", xenon)] for i in group}
    for state in source_states:
        assert len({moon_by_province[i] for i in state["provinces"]}) == 1
    mon = sorted(i for i in old_muno if membership[i]["owner"] == "MON")
    ring = sorted((i for i in old_muno if membership[i]["owner"] not in {"MUN", "MON"}), key=lambda i: (membership[i]["owner"], i))
    assert len(mon) == 4 and len(ring) == 8
    special_centres = {}
    for province_id in mon + ring:
        yy, xx = np.where(ids == province_id)
        special_centres[province_id] = [float(xx.mean()), float(yy.mean())]
    meshes, seams, fixes = {}, {}, {}
    for name, group, special in [("Muno", muno, mon + ring), ("Xenon", xenon, [])]:
        meshes[name], seams[name], fixes[name] = province_mesh(group, special, ids, special_centres, 20261128 + (name == "Xenon"))
    # Full-layout image uses the exact requested guide colours, not province RGBs.
    layout = native.copy()
    layout_draw = ImageDraw.Draw(layout)
    layout_draw.rectangle((0, 0, WIDTH - 1, SPACE_BOTTOM - 1), fill="#000000")
    layout_draw.rectangle((MUNO_X, 0, MUNO_X + MOON_W - 1, MOON_H - 1), fill="#404040")
    layout_draw.rectangle((VOID_X, 0, VOID_X + VOID_W - 1, MOON_H - 1), fill="#00137F")
    layout_draw.rectangle((XENON_X, 0, XENON_X + MOON_W - 1, MOON_H - 1), fill="#7F6A00")
    for x0, x1 in [(0, 64), (1536, 1664), (2432, 2560), (4032, 4096)]:
        layout_draw.rectangle((x0, 0, x1 - 1, MOON_H - 1), fill="#808080")
    # Recolour existing divider pixels below the original chart; never paint Flusion.
    arr = np.array(layout)
    divider_mask = np.isin(ids, [i for i, row in rows.items() if row[6] == "meogartha"])
    divider_mask[:SPACE_BOTTOM] = False
    divider_mask[1024:] = False
    arr[divider_mask] = (0, 0, 0)
    layout = Image.fromarray(arr)
    provinces = layout.copy()
    owner_view = layout.copy()
    owners = {"MUN": (90, 94, 103), "XEN": (159, 135, 20), "MON": (237, 230, 195), "GAL": (66, 163, 102), "KTN": (102, 167, 220), "ROQ": (202, 117, 182), "KTZ": (224, 91, 70)}
    province_entries = []
    for name, x in [("Muno", MUNO_X), ("Xenon", XENON_X)]:
        mesh = meshes[name]
        image = np.empty((MOON_H, MOON_W, 3), dtype=np.uint8)
        political = image.copy()
        for i in np.unique(mesh):
            original = membership[int(i)]
            owner = original["owner"] if i in old_muno + old_xenon else ("MUN" if name == "Muno" else "XEN")
            image[mesh == i] = colors[int(i)]
            political[mesh == i] = owners[owner]
            sy, sx = source_boxes[int(i) - 1]
            province_entries.append({"province_id": int(i), "rgb": list(colors[int(i)]), "source_terrain": rows[int(i)][6], "source_continent": int(rows[int(i)][7]), "source_state": original["id"], "source_owner": original["owner"], "proposed_moon": name, "proposed_owner": owner, "source_bbox_xyxy": [sx.start, sy.start, sx.stop, sy.stop], "preview_pixels": int((mesh == i).sum())})
        border = np.zeros(mesh.shape, dtype=bool)
        border[:, 1:] |= mesh[:, 1:] != mesh[:, :-1]
        border[1:] |= mesh[1:] != mesh[:-1]
        political[border] = (35, 35, 35)
        provinces.paste(Image.fromarray(image), (x, 0))
        owner_view.paste(Image.fromarray(political), (x, 0))
    for filename, image in [("layout.png", layout), ("provinces.png", provinces), ("ownership.png", owner_view)]:
        # Exact full-resolution previews, with Flusion pixels unaltered.
        assert np.array_equal(np.asarray(image)[1024:], np.asarray(native)[1024:])
        image.save(OUT / filename)
    # Reader-friendly closeup: both moons at native scale above a compact legend.
    detail = Image.new("RGB", (MOON_W, MOON_H * 2 + 190), "#171b24")
    detail.paste(owner_view.crop((MUNO_X, 0, MUNO_X + MOON_W, MOON_H)), (0, 50))
    detail.paste(owner_view.crop((XENON_X, 0, XENON_X + MOON_W, MOON_H)), (0, MOON_H + 100))
    draw = ImageDraw.Draw(detail)
    label(draw, (15, 10), "MUNO | 210 provinces | centre: Mondkanone Zone", 26)
    label(draw, (15, MOON_H + 60), "XENON | 209 provinces | existing KTZ foothold retained", 26)
    for n, (tag, color) in enumerate(owners.items()):
        x = 20 + n * 202
        draw.rectangle((x, MOON_H * 2 + 155, x + 24, MOON_H * 2 + 179), fill=color)
        label(draw, (x + 33, MOON_H * 2 + 153), tag, 22)
    detail.save(OUT / "ownership_detail.png")
    centre = Image.new("RGB", (720, 800), "#171b24")
    local_box = (MUNO_X + MOON_W // 2 - 120, MOON_H // 2 - 120,
                 MUNO_X + MOON_W // 2 + 120, MOON_H // 2 + 120)
    centre.paste(owner_view.crop(local_box).resize((720, 720), Image.Resampling.NEAREST), (0, 45))
    centre_draw = ImageDraw.Draw(centre)
    label(centre_draw, (15, 10), "MUNO CENTRE | labels are existing state IDs", 23)
    for province_id in mon + ring:
        ys, xs = np.where(meshes["Muno"] == province_id)
        cx = (float(xs.mean()) - (MOON_W // 2 - 120)) * 3
        cy = (float(ys.mean()) - (MOON_H // 2 - 120)) * 3 + 45
        text = str(membership[province_id]["id"])
        label(centre_draw, (cx - 18, cy - 10), text, 21)
    label(centre_draw, (15, 773), "MON white | GAL green | KTN blue | ROQ pink | KTZ red", 18)
    centre.save(OUT / "muno_centre.png")
    # Preserve a directly comparable native-source crop in the review bundle.
    yy, xx = np.where(np.isin(ids, mon))
    cx, cy = (xx.min() + xx.max()) / 2, (yy.min() + yy.max()) / 2
    source = Image.new("RGB", (720, 800), "#171b24")
    source_box = (round(cx) - 65, round(cy) - 65, round(cx) + 65, round(cy) + 65)
    source.paste(native.crop(source_box).resize((720, 720), Image.Resampling.NEAREST), (0, 45))
    source_draw = ImageDraw.Draw(source)
    label(source_draw, (15, 10), "CURRENT MUNO | native province structure", 23)
    for province_id in mon + ring:
        px, py = special_centres[province_id]
        tx, ty = (px - source_box[0]) * 720 / 130, (py - source_box[1]) * 720 / 130 + 45
        label(source_draw, (tx - 18, ty - 10), str(membership[province_id]["id"]), 21)
    label(source_draw, (15, 773), "708 centre | 709 north | 707 southwest | 710 southeast", 18)
    source.save(OUT / "mon_source_structure.png")
    top = provinces.crop((0, 0, WIDTH, 1024)).resize((2048, 512), Image.Resampling.NEAREST)
    presentation = Image.new("RGB", (2048, 610), "#171b24")
    presentation.paste(top, (0, 55))
    draw = ImageDraw.Draw(presentation)
    label(draw, (18, 13), "PROPOSED PROVINCES | 419 recycled space land IDs | both moons exactly 2:1", 26)
    for x, text in [(60, "MUNO: 210"), (845, "VOID OCEAN"), (1320, "XENON: 209")]:
        label(draw, (x, 74), text, 25)
    label(draw, (18, 575), "Planning preview only. Province colours are IDs; guide blue marks the void-ocean footprint.", 20)
    presentation.save(OUT / "province_preview.png")
    # Candidate reference index: numeric matches require scope-aware human review.
    province_pattern = re.compile(r"(?<![\w.])\d+(?![\w.])")
    province_tokens = set(map(str, pool))
    names = re.compile(r"muno|xenon|mondkanone|doughland|jublio|merries", re.I)
    references = []
    for root_name in ["common", "events", "history", "interface", "localisation", "map"]:
        for path in sorted((ROOT / root_name).rglob("*")):
            if path.suffix.lower() not in {".txt", ".csv", ".lua", ".gui", ".gfx", ".yml"} or path.stat().st_size > 4_000_000:
                continue
            text = read_text(path)
            id_hits = sum(token in province_tokens for token in province_pattern.findall(text))
            name_hits = len(names.findall(text))
            if id_hits or name_hits:
                references.append({"path": path.relative_to(ROOT).as_posix(), "province_id_candidate_hits": id_hits, "body_name_hits": name_hits})
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip()
    reference_mon, _ = native_mon_stamp(ids, mon, MON_REFERENCE_SCALE)
    mon_mask = np.isin(meshes["Muno"], mon)
    reference_pixels, mon_pixels = int((reference_mon > 0).sum()), int(mon_mask.sum())
    latitude_weights = np.cos((.5 - (np.arange(MOON_H) + .5) / MOON_H) * math.pi)[:, None]
    spherical_area_ratio = float((mon_mask * latitude_weights).sum() / ((reference_mon > 0) * latitude_weights).sum())
    assert 1.95 < mon_pixels / reference_pixels < 2.05
    assert 1.95 < spherical_area_ratio < 2.05
    report = {"date": "2026-11-28", "revision": 3, "branch": branch, "planning_only": True, "native_size": [WIDTH, HEIGHT], "moon_size": [MOON_W, MOON_H], "bar_width": BAR_W,
              "border_generation": "More strongly jittered spherical sites with four-scale sphere-domain warping; tiny raster fragments absorbed before allocating province IDs.",
              "mon_structure": {"central_state": 708, "northern_sector_state": 709, "southwest_sector_state": 707, "southeast_sector_state": 710, "native_province_ids": mon, "source_scale": MON_SOURCE_SCALE, "reference_source_scale": MON_REFERENCE_SCALE, "target_area_multiplier": MON_AREA_MULTIPLIER, "reference_preview_pixels": reference_pixels, "preview_pixels": mon_pixels, "pixel_area_multiplier": mon_pixels / reference_pixels, "spherical_area_multiplier": spherical_area_ratio, "native_mask_equality_asserted": True, "core_neighbours_asserted": True},
              "layout_top_left_xywh": {"muno": [MUNO_X, 0, MOON_W, MOON_H], "void": [VOID_X, 0, VOID_W, MOON_H], "xenon": [XENON_X, 0, MOON_W, MOON_H], "extended_divider": [0, MOON_H, WIDTH, SPACE_BOTTOM - MOON_H]},
              "pool_count": len(pool), "muno_count": len(muno), "xenon_count": len(xenon), "source_state_count": len(source_states), "source_body_continents": dict(Counter(rows[i][7] for i in pool)),
              "six_continent_1_exceptions": [i for i in pool if rows[i][7] == "1"], "excluded_top_band_divider_ids": sorted(dividers),
              "old_muno_ids": old_muno, "old_xenon_ids": old_xenon,
              "source_sha256": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in [definitions, ROOT / "map/provinces.bmp", ROOT / "map/continent.txt", ROOT / "map/adjacencies.csv"]},
              "candidate_seam_pairs": seams, "pixel_vertex_repairs": fixes, "source_states": source_states, "provinces": sorted(province_entries, key=lambda p: p["province_id"]), "reference_candidates": references,
              "limitations": ["Not an engine-ready map export; blue is a guide colour, not the final void texture.", "State-group assignment stays within a moon; new province positions have not yet been clustered into connected multi-province states.", "Bypass syntax, Through semantics, movement penalties and hidden-line technique require an engine probe.", "Province mesh does not author final terrain, crater art, relief or lore."]}
    write_json("audit.json", report)
    with (OUT / "province_assignment.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        fields = ["province_id", "source_state", "source_owner", "source_terrain", "source_continent", "proposed_moon", "proposed_owner", "preview_pixels"]
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(report["provinces"])
    print(json.dumps({"pool": len(pool), "muno": len(muno), "xenon": len(xenon), "states": len(source_states), "seam_pairs": {k: len(v) for k, v in seams.items()}, "reference_files": len(references), "repairs": fixes, "output": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
