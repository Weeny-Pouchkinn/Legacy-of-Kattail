"""Landmark icons for the bridges, tunnels and canals: the two shores from the map with the crossing between them.

    python agent_tools/crossing_icons.py      draws every icon and the preview sheet, nothing in the mod changes

Output: agent_tools/output/crossing_icons. Each NAME.png has three 32 by 32 frames: open, destroyed and
grey (not built yet). Same style as wonder_icons.py. North is up and the shores are the real states,
moved apart along their true direction so the crossing has room. Every bridge is the same upright viaduct
(user decision), and the ones running north to south are only pivoted slightly.
"""
import math
import re

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from wonder_icons import GRADIENT, K, N, ROOT, Ink, flatten, paint, turned
import wonder_icons

OUTPUT = ROOT / "agent_tools/output/crossing_icons"
GREY = [(214, 214, 210), (184, 184, 180), (154, 154, 152), (128, 128, 126), (104, 104, 102)]
# name: kind, crossing state (or canal province), first shore, second shore, open at game start.
# The shores are state ids. An empty second shore means the canal cuts the first state in two.
CROSSINGS = {
    "Solkatzia Bridge (N)": ("bridge", 1401, (514,), (1564, 213), True),
    "Solkatzia Bridge (SW)": ("bridge", 1402, (1564, 213), (717,), True),
    "Solkatzia Bridge (SE)": ("bridge", 1403, (1564, 213), (715,), True),
    "Norweskian Viaduct": ("bridge", 1903, (924,), (903,), True),
    "Arlenisk Bridge": ("bridge", 1907, (913,), (912,), True),
    "Western Kastran Viaduct": ("bridge", 1909, (252,), (895,), True),
    "Solakean Strait Bridge": ("bridge", 1404, (343,), (334,), False),
    "Laurnaise Viaduct": ("bridge", 1904, (53,), (72,), False),
    "Great Flusioshian Bridge": ("bridge", 1906, (494,), (906,), False),
    "Kotijgrad Bridge": ("bridge", 1908, (1115,), (1121,), False),
    "Eastern Kastran Tunnel": ("tunnel", 1910, (894,), (890,), False),
    "Paluushian Megatunnel": ("tunnel", 1911, (1130,), (344,), False),
    "Pink Sea Canal": ("canal", 6380, (325,), (1560, 821), True),
    "Grand Canal": ("canal", 5199, (742,), (1425,), True),
    "Blasterian Canal": ("canal", 1942, (626,), (31,), True),
    "Antarctic Canal": ("canal", 10571, (441,), (), True),
    "Northern Crabpsian Canal": ("canal", 8726, (93,), (76,), True),
    "Kattenburg Canal": ("canal", 12489, (567,), (566,), False),
    "Felindaltenkat Canal": ("canal", 9117, (95,), (553,), False),
}
GAP = {"bridge": 11.5, "tunnel": 11, "canal": 7}  # Icon pixels between the shores.
TILT = 48  # Degrees. Bridges closer to north and south are pivoted to this angle, so the viaduct stays readable.


def load_map():
    """Province id and state id of every map pixel."""
    rgb = np.asarray(Image.open(ROOT / "map/provinces.bmp").convert("RGB")).astype(np.int64)
    lut, top = np.zeros(1 << 24, np.int32), 0
    for line in (ROOT / "map/definition.csv").read_text("utf-8", errors="replace").splitlines():
        if line[:1].isdigit():
            r = line.split(";")
            lut[(int(r[1]) << 16) | (int(r[2]) << 8) | int(r[3])] = int(r[0])
            top = max(top, int(r[0]))
    provinces, states = lut[(rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]], np.zeros(top + 1, np.int32)
    for path in (ROOT / "history/states").glob("*.txt"):
        text = re.sub(r"#.*", "", path.read_text("utf-8-sig", errors="replace"))
        for p in re.search(r"provinces\s*=\s*\{([^}]*)\}", text)[1].split():
            states[int(p)] = int(re.search(r"\bid\s*=\s*(\d+)", text)[1])
    return provinces, states[provinces]


def shores(provinces, states, kind, where, first, second):
    """Masks of both shores around the crossing, and the points where the crossing lands."""
    spot = np.argwhere((provinces if kind == "canal" else states) == where)
    cy, cx = spot.mean(0).astype(int)
    r = 110
    ys, xs = np.clip(np.arange(cy - r, cy + r), 0, states.shape[0] - 1), np.arange(cx - r, cx + r) % states.shape[1]
    st, pr = states[ys][:, xs], provinces[ys][:, xs]
    a = np.isin(st, first)
    if second:
        b = np.isin(st, second)
        if kind == "canal":
            a, b = a & (pr != where), b & (pr != where)
    else:
        # One state on both sides: split it along the middle of the canal province.
        middle = np.argwhere(pr == where)[:, 1].mean()
        left = np.arange(2 * r)[None] < middle
        a, b = a & left, a & ~left
    spot = np.argwhere((pr if kind == "canal" else st) == where)

    def landing(mask):
        pts = np.argwhere(mask)
        d = ((pts[:, None] - spot[None]) ** 2).sum(2).min(1)
        return pts[d <= d.min() + 2].mean(0)
    return a, b, landing(a), landing(b)


def place(mask, origin, at, scale):
    """State mask drawn on the icon canvas with its map point `origin` at icon point `at`."""
    soft = Image.fromarray((mask * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(.9))
    s = 1 / (scale * K)
    out = soft.transform((N * K, N * K), Image.AFFINE, (s, 0, origin[1] - at[0] * K * s, 0, s, origin[0] - at[1] * K * s), Image.BICUBIC)
    ink = Ink()
    ink.mask.paste(out.point(lambda v: 255 if v > 118 else 0))
    ink.d = ImageDraw.Draw(ink.mask)
    return ink


def layout(a, b, pa, pb, kind):
    """Positions and scales so that both shores and the gap fill the icon."""
    axis = np.array([pb[1] - pa[1], pb[0] - pa[0]], float)
    if np.hypot(*axis) < 1:
        ma, mb = np.argwhere(a).mean(0), np.argwhere(b).mean(0)
        axis = np.array([mb[1] - ma[1], mb[0] - ma[0]])
    axis /= np.hypot(*axis)
    gap = GAP[kind]
    if kind == "bridge" and abs(axis[1]) > math.sin(math.radians(TILT)):
        tilt = math.radians(TILT)
        axis = np.array([math.copysign(math.cos(tilt), axis[0]), math.copysign(math.sin(tilt), axis[1])])
    best = None
    ea, eb = (np.argwhere(m)[:, ::-1] - p[::-1] for m, p in ((a, pa), (b, pb)))
    # The smaller shore may be drawn up to 1.7 times larger than true scale next to the other one.
    ratio = math.sqrt(len(ea) / len(eb))
    sb = min(max(ratio, 1 / 1.7), 1.7)
    for scale in np.linspace(1.1, .08, 120):
        qa, qb = ea * scale - axis * gap / 2, eb * scale * sb + axis * gap / 2
        lo, hi = np.minimum(qa.min(0), qb.min(0)), np.maximum(qa.max(0), qb.max(0))
        if hi[0] - lo[0] <= 30 and hi[1] - lo[1] <= 26.5:
            best = np.array([16, 15.2]) - (lo + hi) / 2
            break
    return best - axis * gap / 2, best + axis * gap / 2, scale, scale * sb


def span(kind, qa, qb):
    """The crossing between two icon points, drawn along its own axis."""
    middle, d = (qa + qb) / 2, qb - qa
    length, angle = np.hypot(*d), math.degrees(math.atan2(d[1], d[0]))
    if angle > 90 or angle <= -90:  # Keep towers on the upper side.
        angle -= math.copysign(180, angle)
    h = length / 2 + 1.6

    def t(*p): return turned(p, angle, middle)
    i = Ink()
    if kind == "bridge":
        i.poly(*t((-h, .4), (h, .4), (h, 2.1), (-h, 2.1)))
        for x in (-h * .5, h * .5):
            i.poly(*t((x - .75, -5.2), (x + .75, -5.2), (x + .75, 4.2), (x - .75, 4.2)))
        sag = [(x, -4.6 + 4.6 * (1 - (x / (h * .5)) ** 2)) for x in np.linspace(-h * .5, h * .5, 16)]
        i.line(*t(*sag), w=.95).line(*t((-h * .5, -4.6), (-h, .8)), w=.95).line(*t((h * .5, -4.6), (h, .8)), w=.95)
    elif kind == "tunnel":
        for x in np.linspace(-length * .27, length * .27, 3):
            i.poly(*t((x - .95, -1.2), (x + .95, -1.2), (x + .95, 1.2), (x - .95, 1.2)))
        for x in (-h - .6, h + .6):
            # Mouth of the tunnel.
            (cx, cy), = t((x, 0))
            i.oval(cx, cy, 3).oval(cx, cy, 1.5, on=0)
    else:
        # A ship seen from above, sailing across the axis.
        hull = [(0, -7), (1.5, -4.4), (1.6, 4.6), (.9, 6.4), (-.9, 6.4), (-1.6, 4.6), (-1.5, -4.4)]
        i.poly(*t(*hull)).poly(*t((-.8, 1.6), (.8, 1.6), (.8, 2.7), (-.8, 2.7)), on=0)
    return i, t


def smoke(ruin):
    """The base game's wisp of smoke, near the middle but clear of the land."""
    land = np.asarray(ruin)[:12 * K]
    x = min(range(5, 28), key=lambda c: land[:, (c - 2) * K:(c + 3) * K].mean() + 2 * abs(c - 16))
    ink = Ink().oval(x, 9.6, 1.7).poly((x - 1.6, 9.2), (x + .6, 5.6), (x + 1.6, 9.2))
    return ink.line((x + .4, 6.8), (x + 1.2, 5.4), (x - .4, 3.8), (x + .6, 2), w=.9)


def draw(provinces, states, kind, where, first, second):
    a, b, pa, pb = shores(provinces, states, kind, where, first, second)
    qa, qb, sa, sb = layout(a, b, pa, pb, kind)
    land = [place(a, pa, qa, sa), place(b, pb, qb, sb)]
    if kind == "canal":
        # Quays: a straight channel of even width, whatever the coast does.
        d = (qb - qa) / np.hypot(*(qb - qa))
        for ink, q, s in zip(land, (qa, qb), (1, -1)):
            side = np.array([-d[1], d[0]]) * 40
            edge = q + d * s * .6
            ink.poly(*[tuple(p) for p in (edge - side, edge + side, edge + side + d * s * 40, edge - side + d * s * 40)], on=0)
    ink, t = span(kind, qa, qb)
    whole = flatten([*land, ink], .8)
    broken, _ = span(kind, qa, qb)
    wide = 40
    if kind == "canal":
        broken = Ink()
        for x, y, r in ((-1.6, -3, 1.7), (1.4, -1, 1.9), (-.6, 1.6, 2), (1.7, 3.6, 1.5), (-1.9, 4.4, 1.3)):
            broken.poly(*t((x - r, y + r * .7), (x - r * .5, y - r), (x + r * .6, y - r * .7), (x + r, y + r * .6)))
    else:
        broken.poly(*t((-2.4, -wide), (-1, -2), (-2.6, .5), (-1.4, wide), (2, wide), (3, 1), (1.2, -1.5), (2.6, -wide)), on=0)
    ruin = flatten([*land, broken], .8)
    wisp = smoke(ruin)
    halo = wisp.mask.filter(ImageFilter.GaussianBlur(.5 * K)).point(lambda v: 255 if v > 25 else 0)
    ruin = ImageChops.lighter(ImageChops.subtract(ruin, halo), wisp.mask)
    return paint(whole), paint(ruin), grey(whole)


def grey(mask):
    """Not built yet."""
    wonder_icons.GRADIENT, kept = GREY, wonder_icons.GRADIENT
    try:
        return paint(mask)
    finally:
        wonder_icons.GRADIENT = kept


def sheet(icons):
    font, small = (ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", s) for s in (17, 13))
    title = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", 26)
    cols, w, h, top = 4, 462, 196, 90
    im = Image.new("RGB", (cols * w + 20, top + math.ceil(len(icons) / cols) * h + 12), (30, 32, 34))
    d = ImageDraw.Draw(im)
    d.text((20, 14), "Bridges, tunnels and canals as Monuments", font=title, fill=(240, 236, 228))
    d.text((20, 50), "Each card: open, destroyed, not built yet, and the same at game size (32 px). The shores are the real states.", font=font, fill=(170, 170, 168))
    for k, (name, frames) in enumerate(icons.items()):
        x, y = 10 + k % cols * w, top + k // cols * h
        d.rounded_rectangle((x + 5, y + 5, x + w - 5, y + h - 5), 6, fill=(41, 43, 46))
        d.text((x + 16, y + 10), name, font=font, fill=(236, 232, 224))
        d.text((x + w - 16, y + 13), "exists at start" if CROSSINGS[name][4] else "buildable", font=small, fill=(150, 150, 148), anchor="ra")
        for j, f in enumerate(frames):
            big = f.resize((N * 4, N * 4), Image.BICUBIC)
            im.paste(big, (x + 62 + j * 132, y + 46), big)
            im.paste(f, (x + 18, y + 46 + j * 42), f)
    im.save(OUTPUT / "preview.png")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    provinces, states = load_map()
    icons = {}
    for name, (kind, where, first, second, _) in CROSSINGS.items():
        frames = draw(provinces, states, kind, where, first, second)
        strip = Image.new("RGBA", (3 * N, N))
        for j, f in enumerate(frames):
            strip.paste(f, (j * N, 0))
        strip.save(OUTPUT / (re.sub(r"\W+", "_", name.lower()).strip("_") + ".png"))
        icons[name] = frames
    sheet(icons)
    print(f"{len(icons)} icons and preview.png in {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
