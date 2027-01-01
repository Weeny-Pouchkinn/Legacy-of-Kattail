"""Build and paint the infantry soldiers in the vehicle camouflage colours and render proposals.

    python agent_tools/infantry_camo.py all [--only katzen loxian]
    python agent_tools/infantry_camo.py export --dest FOLDER

Only cloth and helmets are repainted, on the soldiers' existing UVs. Fur, skin, leather, boots and
guns keep their texture. Roqualian infantry deliberately has no camouflage. See vehicle_camo.md.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_closing, binary_dilation, binary_opening, distance_transform_edt, gaussian_filter

import soldier_parts as P
import vehicle_camo as V

SIZE = 1024
CACHE = V.ROOT / "agent_tools/cache/infantry_camo"
IDLE = V.GAME / "gfx/models/units/GER_infantry_idle_mg.anim"
# Suffixes read by the game when a division is acclimatized (see vanilla common/acclimatation.txt).
SUFFIX = {"woodland": "", "desert": "_desert", "tundra": "_snow", "grey": "_grey", "imperial": "_imperial"}
CLIMATES = ["woodland", "desert", "tundra", "grey"]
# Outlines of the cloth on the texture, as thousandths of its width and height.
SHARED = {
    "sleeve": [(235, 30), (262, 0), (350, 0), (500, 45), (462, 300), (325, 330), (285, 290)],
    "trousers": [(484, 112), (838, 112), (838, 365), (800, 392), (520, 392), (484, 362)],
    "tunic": [(0, 595), (585, 595), (585, 1000), (0, 1000)],
    "helmet": [(585, 790), (670, 712), (800, 712), (885, 830), (850, 1000), (640, 1000)],
}
KATZEN = {
    "tunic": [(0, 295), (300, 295), (300, 1000), (0, 1000)],
    "sleeves": [(502, 735), (945, 735), (945, 1000), (502, 1000)],
    "trousers": [(305, 435), (490, 435), (562, 470), (562, 680), (500, 712), (305, 716)],
    "helmet": [(745, 0), (1000, 0), (1000, 236), (745, 236)],
}
# leather(r, g, b) finds straps and badges on the tunic. stretch squeezes the pattern along x, y, z
# and patch is the patch length as a share of the soldier's height.
UNITS = {
    "katzen": dict(label="Katzen, field cap", mesh=CACHE / "katzen.mesh", texture=CACHE / "katzen_atlas.png", cloth=KATZEN,
                   leather=lambda r, g, b: r > g + 6, stretch=(.42, 2.3, .42), patch=.12, schemes=["imperial", *CLIMATES]),
    "katzen_pickelhaube": dict(label="Katzen, pickelhaube", mesh=CACHE / "katzen_pickelhaube.mesh", texture=CACHE / "katzen_atlas.png",
                               cloth=KATZEN, leather=lambda r, g, b: r > g + 6, stretch=(.42, 2.3, .42), patch=.12,
                               seed="katzen", helmet=True, schemes=["imperial", *CLIMATES]),
    "loxian": dict(label="Loxian (fine blotches)", mesh=V.SOURCES / "loxian/loxian_infantry.mesh", cloth=SHARED,
                   leather=lambda r, g, b: r > b + 22, stretch=(1, 1, 1), patch=.085, smooth=True),
    "sobaki": dict(label="Sobaki (broad patches)", mesh=V.SOURCES / "sobaki/sobaki_infantry.mesh", cloth=SHARED,
                   leather=lambda r, g, b: r > b + 22, stretch=(1, 1, 1), patch=.155, contrast=.65),
    # The generic soldier already wears a pattern under modern gear, so its tones are recoloured instead.
    "solakean": dict(label="Solakean (human, no mask)", mesh=V.GAME / "gfx/models/units/western_european_infantry.mesh",
                     texture=V.SOURCES / "western_europe_infantry_diffuse.dds", recolour=True,
                     cloth=dict(SHARED, trousers=[(484, 0), (850, 0), (850, 365), (815, 484), (500, 484), (484, 362)])),
    "generic": dict(label="Generic (masked)", mesh=CACHE / "generic.mesh",
                    texture=V.SOURCES / "western_europe_infantry_diffuse.dds", recolour=True, masked=True,
                    cloth=dict(SHARED, trousers=[(484, 0), (850, 0), (850, 365), (815, 484), (500, 484), (484, 362)])),
}
# Tan, green, brown and black of the generic pattern, and the same four for each scheme. Never black.
OLD_TONES = ((170, 155, 112), (90, 112, 60), (112, 80, 56), (40, 42, 38))
NEW_TONES = {
    "woodland": ((103, 108, 71), (80, 90, 56), (88, 70, 49), (60, 70, 46)),
    "desert": ((187, 168, 129), (166, 145, 106), (124, 95, 65), (137, 125, 86)),
    "tundra": ((201, 204, 199), (160, 165, 158), (113, 99, 80), (118, 126, 107)),
    "grey": ((92, 95, 96),) * 4,
}
GEAR = {"woodland": (70, 76, 50), "desert": (146, 126, 90), "tundra": (138, 143, 136), "grey": (74, 77, 78)}
# Vest, belt, neck scarf, pouch and knee pad of the generic soldier.
GEAR_SHAPES = [[(38, 622), (200, 622), (200, 750), (310, 750), (310, 622), (467, 622), (467, 750), (585, 750),
                (585, 862), (0, 862), (0, 745), (38, 745)],
               [(828, 675), (1000, 675), (1000, 785), (828, 785)], [(850, 272), (985, 272), (985, 462), (850, 462)],
               [(495, 295), (520, 280), (580, 280), (604, 310), (604, 350), (580, 385), (520, 385), (495, 350)]]


# Katzenartig Imperium uniform: one plain colour for each piece. Jacket 506B97 and trousers 7D6856 are the user's choice. The field cap matches the jacket.
IMPERIAL = {"tunic": (80, 107, 151), "sleeves": (80, 107, 151), "helmet": (80, 107, 151), "trousers": (125, 104, 86), "boots": (40, 34, 31)}
BOOTS = [(300, 726), (502, 726), (502, 1000), (300, 1000)]
HEAD = [(794, 460), (1000, 460), (1000, 676), (820, 676), (794, 640)]


def box(image, area, colour):
    left, top, right, bottom = (round(v * SIZE) for v in area)
    image[top:bottom, left:right] = colour


def atlas():
    """The current Katzen texture, with an unused corner cleared for the crown of the field cap."""
    image = Image.open(V.SOURCES / "katzen/katzen_infantry_diffuse.dds").convert("RGB").resize((SIZE, SIZE), Image.BICUBIC)
    old = np.asarray(image).copy()
    box(old, (.745, 0, 1, .24), (110, 110, 110))
    Image.fromarray(old).save(CACHE / "katzen_atlas.png")


# Middle line and half width of each fleur-de-lys petal, from the band upwards.
PETALS = [([(0, -.03), (0, .06), (0, .15), (0, .22), (0, .31)], (.018, .040, .058, .040, .002)),
          ([(0, -.05), (0, -.10), (0, -.17)], (.020, .032, .002)),
          ([(-.10, -.04), (.10, -.04)], (.020, .020))]
for side in (-1, 1):
    PETALS += [([(side * x, y) for x, y in ((.030, -.03), (.062, .05), (.105, .12), (.160, .135), (.190, .09), (.178, .045))],
                (.014, .026, .032, .032, .024, .002)),
               ([(side * x, y) for x, y in ((.022, -.05), (.058, -.095), (.115, -.115))], (.012, .02, .002))]
EMBLEM = (.4575, .295, .50)  # Centre and size on the helmet texture, whose crown lies further down.
COCKADES = (.1775, .740)
EAGLE = (.305, .185, .635, .447)


def emblem():
    """Height map of the fleur-de-lys on the helmet texture."""
    y, x = (np.mgrid[:SIZE, :SIZE] + .5) / SIZE
    x, y = (x - EMBLEM[0]) / EMBLEM[2], (y - EMBLEM[1]) / EMBLEM[2]
    height = np.zeros((SIZE, SIZE), np.float32)
    near = (np.abs(x) < .3) & (np.abs(y) < .4)
    for line, width in PETALS:
        t = np.linspace(0, len(line) - 1, 90)
        points = np.array([[np.interp(v, range(len(line)), [p[k] for p in line]) for k in (0, 1)] for v in t])
        for (px, py), w in zip(points, np.interp(t, range(len(width)), width)):
            height[near] = np.maximum(height[near], 1 - ((x[near] - px) ** 2 + (y[near] - py) ** 2) / w ** 2)
    return np.sqrt(height.clip(0))


def paint_helmet(schemes):
    """Swap the Prussian eagle for a fleur-de-lys and camouflage the leather, leaving brass and straps."""
    folder, spec = P.HELMET.parent, UNITS["katzen_pickelhaube"]
    load = lambda kind: np.asarray(Image.open(folder / f"GER_helmet_{kind}.dds").convert("RGBA").resize((SIZE, SIZE), Image.BICUBIC)).astype(np.float32)
    raised = emblem()
    shape = gaussian_filter((raised > 0).astype(np.float32), .8)[..., None]
    slope_y, slope_x = np.gradient(gaussian_filter(raised, 2.5))
    shine = (.62 + .38 * raised - 9 * slope_y - 5 * slope_x).clip(.3, 1.35)[..., None]
    left, top, right, bottom = (round(v * SIZE) for v in EAGLE)
    inside = np.zeros((SIZE, SIZE), np.float32)
    inside[top:bottom, left:right] = 1
    # Plain leather near the eagle, used to cover it in every map.
    ground = (slice(round(.47 * SIZE), round(.55 * SIZE)), slice(round(.60 * SIZE), round(.66 * SIZE)))
    maps = {}
    for kind in ("diffuse", "normal", "specular"):
        old = load(kind)
        # Keep the chin strap, cockades and spike base, which reach into the box.
        clean = np.median(old[ground].reshape(-1, 4), axis=0)
        cover = gaussian_filter(inside * keep_eagle(), 1.5)[..., None]
        maps[kind] = old * (1 - cover) + clean * cover
        # The user wants no cockades, so plain leather replaces them and the loops they hang from.
        y, x = (np.mgrid[:SIZE, :SIZE] + .5) / SIZE
        for centre in COCKADES:
            reach = np.sqrt(((x - centre) / .074) ** 2 + ((y - .447) / .092) ** 2)
            blend = gaussian_filter((reach < 1).astype(np.float32), 9)[..., None]
            around = np.median(maps[kind][(reach > 1.15) & (reach < 1.5)].reshape(-1, 4), axis=0)
            maps[kind] = maps[kind] * (1 - blend) + around * blend
    maps["specular"] = maps["specular"] * (1 - shape) + np.median(load("specular")[round(.80 * SIZE):round(.86 * SIZE), round(.45 * SIZE):round(.47 * SIZE)].reshape(-1, 4), axis=0) * shape
    for kind in ("normal", "specular"):
        Image.fromarray(maps[kind].clip(0, 255).round().astype(np.uint8)).save(CACHE / f"katzen_helmet_{kind}.png")
    old = maps["diffuse"][..., :3]
    light = old.mean(-1)
    leather = (gaussian_filter(light, 1.5) < 62) & (gaussian_filter(old.max(-1) - old.min(-1), 1.5) < 13)
    leather[round(.70 * SIZE):, round(.785 * SIZE):] = False  # Lining.
    leather = binary_opening(leather, iterations=3)
    soft = gaussian_filter(leather.astype(np.float32), 1)[..., None]
    detail = (light / np.median(light[leather])).clip(.45, 1.4)[..., None]
    part = P.helmet(1)
    points, used = positions(part["p"], part["u0"], part["tri"])
    sample = points / np.array(spec["stretch"], np.float32)
    brass = np.array([188, 160, 98]) * shine
    for scheme in schemes:
        image = old
        if scheme != "imperial":
            colour = camouflage(sample[leather], used[leather], scheme, spec["seed"], 7.4 * spec["patch"])
            image = old.copy()
            image[leather] = colour * detail[leather]
            image = old * (1 - soft) + image * soft
        image = image * (1 - shape) + brass * shape
        Image.fromarray(image.clip(0, 255).round().astype(np.uint8)).save(CACHE / f"katzen_helmet_{scheme}.png")


def keep_eagle():
    """Limit the eagle's cover to a rounded shape between the strap and the spike base."""
    y, x = (np.mgrid[:SIZE, :SIZE] + .5) / SIZE
    strap = (x - .4575) ** 2 / .245 ** 2 + (y - .37) ** 2 / .178 ** 2 < 1
    base = (x - .4575) ** 2 + (y - .511) ** 2 < .091 ** 2
    return (strap & ~base).astype(np.float32)


def camouflage(sample, inner, scheme, seed, wavelength):
    ground, patches = V.SCHEMES[scheme]
    colour = np.tile(np.array(ground, np.float32), (len(sample), 1))
    for tone, share, number in patches:
        value = V.field(sample, number + zlib.crc32(seed.encode()) % 997, wavelength)
        blend = np.clip((value - np.quantile(value[inner], 1 - share)) / .5 + .5, 0, 1)[:, None]
        colour += (np.array(tone, np.float32) - colour) * blend
    return colour


def cover_face(image, scheme):
    """Hide skin and hair under a knitted cover and paint the goggles."""
    face = gaussian_filter(outline([HEAD]).astype(np.float32), 1)[..., None]
    y, x = np.mgrid[:SIZE, :SIZE]
    knit = 1 + .07 * np.sin(y * 1.1) + .04 * np.sin(x * .9)
    knit *= 1 - .16 * np.exp(-((y / SIZE - .575) / .020) ** 2)  # Goggle strap.
    colour = np.array(GEAR[scheme], np.float32) * .70
    image = image * (1 - face) + colour * knit[..., None] * face
    box(image, (.285, .37, .385, .55), (39, 41, 42))
    left, top, right, bottom = (round(v * SIZE) for v in (.387, .37, .485, .55))
    u, v = np.meshgrid(np.linspace(0, 1, right - left), np.linspace(0, 1, bottom - top))
    glare = np.exp(-((u + v * .35 - .42) / .07) ** 2) * .6 + np.exp(-((u + v * .35 - .60) / .03) ** 2) * .35
    image[top:bottom, left:right] = np.array([48, 62, 70]) * (1.15 - .5 * v)[..., None] + 120 * glare[..., None]
    return image


def outline(shapes):
    image = Image.new("1", (SIZE, SIZE))
    for shape in shapes:
        ImageDraw.Draw(image).polygon([(x * SIZE / 1000, y * SIZE / 1000) for x, y in shape], fill=1)
    return np.asarray(image).copy()


def recolour(unit, schemes):
    """Swap the tones of an existing pattern and its gear, keeping folds and equipment."""
    old = np.asarray(Image.open(texture(unit)).convert("RGB").resize((SIZE, SIZE), Image.BICUBIC)).astype(np.float32)
    smooth = np.dstack([gaussian_filter(old[..., k], 2.5) for k in range(3)])
    tones = np.array(OLD_TONES, np.float32)
    # Compare hue more than brightness, so folds do not change the tone.
    space = lambda c: np.stack([c.mean(-1) * .6, (c[..., 0] - c[..., 1]) * 2, (c[..., 1] - c[..., 2])], -1)
    distance = ((space(smooth)[:, :, None] - space(tones)) ** 2).sum(-1)
    weight = np.exp(-(distance - distance.min(-1, keepdims=True)) / 60)
    weight /= weight.sum(-1, keepdims=True)
    light = old.mean(-1)
    fold = (light / np.maximum(weight @ tones.mean(-1), 1)).clip(.5, 1.35)
    gear = outline(GEAR_SHAPES)
    cloth = outline(UNITS[unit]["cloth"].values()) & ~gear
    gear_fold = (light / np.median(light[gear])).clip(.4, 1.5)
    masks = [gaussian_filter(m.astype(np.float32), .8)[..., None] for m in (cloth, gear)]
    for scheme in schemes:
        # One plain colour would show the old pattern's outlines, so soften its folds.
        plain = len(set(NEW_TONES[scheme])) == 1
        pattern = weight @ np.array(NEW_TONES[scheme], np.float32) * (gaussian_filter(fold, 5) ** .5 if plain else fold)[..., None]
        kit = np.array(GEAR[scheme], np.float32) * gear_fold[..., None]
        image = old * (1 - masks[0] - masks[1]).clip(0, 1) + pattern * masks[0] + kit * masks[1]
        if UNITS[unit].get("masked"):
            image = cover_face(image, scheme)
        Image.fromarray(image.clip(0, 255).round().astype(np.uint8)).save(CACHE / f"{unit}_{scheme}.png")
    return f"{unit}: recoloured"


def texture(unit):
    spec = UNITS[unit]
    return spec.get("texture", spec["mesh"].with_name(spec["mesh"].stem + "_diffuse.dds"))


def positions(p, uv, tri):
    """Rest position on the soldier for every texture pixel, so the pattern crosses the seams."""
    points, used = np.zeros((SIZE, SIZE, 3), np.float32), np.zeros((SIZE, SIZE), bool)
    for face in tri:
        q = uv[face] * SIZE
        lo, hi = np.floor(q.min(0)).astype(int).clip(0), np.ceil(q.max(0) + 1).astype(int).clip(max=SIZE)
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
        e1, e2 = q[1] - q[0], q[2] - q[0]
        det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-9 or not gx.size:
            continue
        w1 = ((gx - q[0, 0]) * e2[1] - (gy - q[0, 1]) * e2[0]) / det
        w2 = ((gy - q[0, 1]) * e1[0] - (gx - q[0, 0]) * e1[1]) / det
        inside = (w1 >= -.01) & (w2 >= -.01) & (w1 + w2 <= 1.01)
        rows, cols = np.nonzero(inside)
        points[rows + lo[1], cols + lo[0]] = np.stack([1 - w1 - w2, w1, w2], -1)[inside] @ p[face]
        used[rows + lo[1], cols + lo[0]] = True
    return points[tuple(distance_transform_edt(~used, return_distances=False, return_indices=True))], used


LEATHER = (37, 37, 38)


def ear_area(a):
    """Texture pixels that only the two ears use, with darker seams towards the head and edges."""
    part = V.parts(a["p"], a["tri"])
    low = np.array([a["p"][a["tri"][part == k]][..., 1].min() for k in range(part.max() + 1)])
    ear = np.isin(part, np.nonzero((low > 6.8) & (np.bincount(part) == 174))[0])
    assert ear.sum() == 348, "The ears were not found"
    points, mine = positions(a["p"], a["u0"] % 1.000001, a["tri"][ear])
    _, others = positions(a["p"], a["u0"] % 1.000001, a["tri"][~ear])
    area = binary_dilation(mine, iterations=4) & ~others
    shade = np.ones((SIZE, SIZE), np.float32)
    height = points[..., 1]
    shade[mine] = (.80 + .35 * ((height[mine] - 6.95) / .5)).clip(.7, 1.15)
    return area, shade


# Who wears what. Each look has a normal, desert and snow texture, which the game swaps by itself.
LOOKS = {
    "katzen_pickelhaube": ("Imperial blue, pickelhaube", "imperial", "AUR KTZ KTW"),
    "katzen_grey": ("Grey, field cap", "grey", "SIL CLE PAW NEU"),
    "katzen": ("Woodland, field cap", "woodland", "AKR BLM BSS CAT CHE DOM ELO FKN FOD FRA FSR HIM HYP IMF KKH KKN KPK KTV KVK LIO MEC MEO MEW NAV NDR NKB OST PMB PRL PTQ RQA STR TAI USR WPR"),
    "loxian": ("Loxian", "woodland", "Existing Loxian nations"),
    "sobaki": ("Sobaki", "woodland", "Existing Sobaki nations"),
    "solakean": ("Solakean", "woodland", "ALK CRE FST HAR IZW KAR KEP KHA MAC MCF PLA PLR RSA RST SLR SOF TEN"),
    "generic": ("Generic, ski mask", "woodland", "Everyone else"),
}


def nations_sheet():
    """One row for each look: normal, desert and snow, with the nations that get it."""
    cell, row = 480, 400
    image = Image.new("RGB", (420 + cell * 3, 34 + row * len(LOOKS)), (102, 102, 68))
    draw = ImageDraw.Draw(image)
    for c, text in enumerate(("NORMAL", "DESERT", "SNOW")):
        draw.text((432 + c * cell, 8), text, fill="white", font_size=18)
    for r, (look, (title, normal, tags)) in enumerate(LOOKS.items()):
        y = 34 + r * row
        unit = look.replace("_grey", "")
        draw.text((16, y + 20), title, fill="white", font_size=24)
        words, lines = tags.split(), []
        for k in range(0, len(words), 7):
            lines.append(" ".join(words[k:k + 7]))
        draw.multiline_text((16, y + 62), "\n".join(lines), fill=(226, 226, 205), font_size=20, spacing=8)
        for c, scheme in enumerate((normal, "desert", "tundra")):
            image.paste(Image.open(CACHE / f"{unit}_{scheme}_view.png").convert("RGB").resize((cell, row)), (420 + c * cell, y))
    image.save(V.OUTPUT / "review_soldiers.png")
    print("Wrote", V.OUTPUT / "review_soldiers.png")


def paint(unit, schemes):
    spec = UNITS[unit]
    _, a = V.read_mesh(spec["mesh"])
    points, used = positions(a["p"], a["u0"] % 1.000001, a["tri"])
    old = np.asarray(Image.open(texture(unit)).convert("RGB").resize((SIZE, SIZE), Image.BICUBIC)).astype(np.float32)
    light = old.mean(-1)
    cloth, detail = np.zeros((SIZE, SIZE), bool), np.ones((SIZE, SIZE), np.float32)
    pieces = {}
    for name, shape in dict(spec["cloth"], **({"boots": BOOTS} if spec["cloth"] is KATZEN else {})).items():
        region = outline([shape])
        if name == "tunic":
            straps = binary_opening(spec["leather"](*np.moveaxis(old, -1, 0)), iterations=2)
            region &= ~binary_closing(straps, iterations=5)
        pieces[name] = region
        if name != "boots":
            cloth |= region
        # Keep folds and pockets, but drop overall brightness so dark trousers match the tunic.
        inner = region & used
        level = np.median(light[inner])
        around = gaussian_filter(light * region, SIZE / 28) / np.maximum(gaussian_filter(region.astype(np.float32), SIZE / 28), .05)
        ratio = light / np.maximum(around if spec.get("smooth") else .5 * around + .5 * level, 6)
        detail[region] = ratio[region].clip(.35, 1.4) ** spec.get("contrast", 1)
    edge = gaussian_filter(cloth.astype(np.float32), .8)[..., None]
    height = np.ptp(a["p"][:, 1])
    sample = points[cloth] * np.array(spec["stretch"], np.float32)[None] ** -1
    inner = used[cloth]
    ears, ear_shade = ear_area(a) if spec.get("helmet") else (None, None)

    def save(image, scheme):
        if ears is not None:
            # Same leather and pattern as the helmet, so the ears look like part of it.
            if scheme == "imperial":
                cover = np.tile(np.array(LEATHER, np.float32), (ears.sum(), 1))
            else:
                cover = camouflage(points[ears] / np.array(spec["stretch"], np.float32), used[ears], scheme, spec["seed"], 7.4 * spec["patch"])
            image[ears] = cover * ear_shade[ears][:, None]
        Image.fromarray(image.clip(0, 255).round().astype(np.uint8)).save(CACHE / f"{unit}_{scheme}.png")

    for scheme in schemes:
        if scheme == "imperial":
            image = old.copy()
            for name, region in pieces.items():
                soft = gaussian_filter(region.astype(np.float32), .8)[..., None]
                image = image * (1 - soft) + np.array(IMPERIAL[name], np.float32) * detail[..., None] * soft
            save(image, scheme)
            continue
        colour = camouflage(sample, inner, scheme, spec.get("seed", unit), height * spec["patch"])
        image = old.copy()
        image[cloth] = colour * detail[cloth][:, None]
        image = old * (1 - edge) + image * edge
        save(image, scheme)
    return (f"{unit}: {cloth[used].mean():.0%} of the used texture is camouflage")


def colour_unit(unit, schemes):
    if UNITS[unit].get("helmet"):
        paint_helmet(schemes)
    return (recolour if UNITS[unit].get("recolour") else paint)(unit, schemes)


def wanted(unit, schemes):
    return [s for s in UNITS[unit].get("schemes", CLIMATES) if s in schemes]


def render(units, schemes):
    job = CACHE / "render.json"
    job.write_text(json.dumps(dict(cache=str(CACHE), idle=str(IDLE),
                                   units={u: dict(mesh=str(UNITS[u]["mesh"]), helmet=UNITS[u].get("helmet", False),
                                                   schemes=wanted(u, schemes)) for u in units})))
    run = subprocess.run([str(V.BLENDER), "-b", "--python-exit-code", "1", "-P",
                          str(V.ROOT / "agent_tools/infantry_camo_blender.py"), "--", str(job)],
                         capture_output=True, text=True, errors="replace")
    if run.returncode:
        raise SystemExit((run.stdout + run.stderr)[-3000:])


def sheet(units):
    V.OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, group in (("katzen", [u for u in units if u.startswith("katzen")]), ("infantry", [u for u in units if not u.startswith("katzen")])):
        if not group:
            continue
        w, h = 480, 400
        schemes = UNITS[group[0]].get("schemes", CLIMATES)
        image = Image.new("RGB", (w * len(schemes), 34 + h * len(group)), (102, 102, 68))
        draw = ImageDraw.Draw(image)
        for c, scheme in enumerate(schemes):
            draw.text((c * w + 12, 8), scheme.upper(), fill="white", font_size=18)
            for r, unit in enumerate(group):
                image.paste(Image.open(CACHE / f"{unit}_{scheme}_view.png").convert("RGB"), (c * w, 34 + r * h))
                if not c:
                    draw.text((10, 42 + r * h), UNITS[unit]["label"], fill=(20, 24, 30), font_size=18)
        image.save(V.OUTPUT / f"proposal_{name}.png")
        print("Wrote", V.OUTPUT / f"proposal_{name}.png")


def details():
    """Close views of the new geometry, with the Loxian legs for comparison."""
    shots = [("katzen_pickelhaube_imperial_front", "Pickelhaube"), ("katzen_pickelhaube_imperial_turned", "Pickelhaube"),
             ("generic_woodland_front", "Ski mask and goggles"), ("generic_woodland_turned", "Ski mask and goggles"),
             ("katzen_imperial_legs", "Katzen legs"), ("loxian_woodland_legs", "Loxian legs")]
    image = Image.new("RGB", (480 * 3, 400 * 2), (102, 102, 68))
    draw = ImageDraw.Draw(image)
    for k, (shot, text) in enumerate(shots):
        x, y = 480 * (k % 3), 400 * (k // 3)
        image.paste(Image.open(CACHE / f"{shot}.png").convert("RGB"), (x, y))
        draw.text((x + 10, y + 8), text, fill=(20, 24, 30), font_size=18)
    image.save(V.OUTPUT / "proposal_details.png")
    print("Wrote", V.OUTPUT / "proposal_details.png")


def export(units, schemes, dest):
    dest.mkdir(parents=True, exist_ok=True)
    for unit in units:
        if UNITS[unit]["mesh"].parent == CACHE:
            (dest / f"lok_{unit}_infantry.mesh").write_bytes(P.rename_diffuse(UNITS[unit]["mesh"].read_bytes(), f"lok_{unit}_infantry_diffuse.dds"))
        if UNITS[unit].get("helmet"):
            for kind in ("normal", "specular", *wanted(unit, schemes)):
                name = kind if kind in ("normal", "specular") else "diffuse" + SUFFIX[kind]
                subprocess.run(["magick", str(CACHE / f"katzen_helmet_{kind}.png"), "-resize", "512x512", "-define", "dds:compression=dxt5",
                                "-define", "dds:mipmaps=9", str(dest / f"lok_katzen_helmet_{name}.dds")], check=True)
        for scheme in wanted(unit, schemes):
            target = dest / f"lok_{unit}_infantry_diffuse{SUFFIX[scheme]}.dds"
            subprocess.run(["magick", str(CACHE / f"{unit}_{scheme}.png"), "-define", "dds:compression=dxt1",
                            "-define", "dds:mipmaps=10", str(target)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stages", nargs="+", choices=["all", "build", "paint", "render", "sheet", "export"])
    parser.add_argument("--only", nargs="+", choices=list(UNITS), default=list(UNITS))
    parser.add_argument("--schemes", nargs="+", choices=list(SUFFIX), default=list(SUFFIX))
    parser.add_argument("--dest", type=Path)
    args = parser.parse_args()
    stages = {"build", "paint", "render", "sheet"} if "all" in args.stages else set(args.stages)
    if "export" in stages and not args.dest:
        parser.error("export needs --dest")
    CACHE.mkdir(parents=True, exist_ok=True)
    if "build" in stages:
        for unit in args.only:
            if UNITS[unit]["mesh"].parent == CACHE:
                print(f"{unit}: {P.build(unit, CACHE)} triangles")
    if "paint" in stages:
        atlas()
        with ProcessPoolExecutor(min(6, V.WORKERS)) as pool:
            for line in pool.map(colour_unit, args.only, [wanted(u, args.schemes) for u in args.only]):
                print(line)
    if "render" in stages:
        render(args.only, args.schemes)
    if "sheet" in stages:
        sheet(args.only)
        if len(args.only) == len(UNITS):
            details()
            nations_sheet()
    if "export" in stages:
        export(args.only, args.schemes, args.dest)


if __name__ == "__main__":
    sys.exit(main())
