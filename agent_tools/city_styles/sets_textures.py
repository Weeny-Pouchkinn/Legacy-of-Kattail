"""Prototype textures for the Paluush Renaissance and Katzen fortress city sets. Procedural drawing only.
Run species_urban.py first. Writes to agent_tools/output/modern_cities."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'agent_tools/output/modern_cities'
rng = np.random.default_rng(21)
C = 128


class Atlas:
    """4 x 4 cells of 128 px: diffuse, night glow and specular. The game glows in the diffuse colour."""

    def __init__(self, name):
        self.name = name
        self.diff, self.glow = Image.new('RGB', (512, 512), (128, 128, 128)), Image.new('L', (512, 512), 0)
        self.spec = Image.new('RGBA', (512, 512), (0, 20, 0, 30))
        self.d, self.g, self.s = [ImageDraw.Draw(i) for i in (self.diff, self.glow, self.spec)]

    def cell(self, i, base, grain=0, spec=(16, 24)):
        x, y = i % 4 * C, i // 4 * C
        a = np.array(base) + rng.normal(0, grain, (C, C, 1)) if grain else np.broadcast_to(base, (C, C, 3))
        self.diff.paste(Image.fromarray(a.clip(0, 255).astype(np.uint8)), (x, y))
        self.s.rectangle((x, y, x + 127, y + 127), fill=(0, spec[0], 0, spec[1]))
        return x, y

    def windows(self, i, cols, rows, size, glass, lit, warm, arch=False, frame=None, shutter=None):
        x0, y0 = i % 4 * C, i // 4 * C
        w, h = size
        for r in range(rows):
            for c in range(cols):
                x, y = x0 + int((c + .5) * C / cols - w / 2), y0 + int((r + .5) * C / rows - h / 2)
                on = rng.random() < lit
                if shutter:
                    self.d.rectangle((x - w // 2 - 1, y, x + w + w // 2 + 1, y + h), fill=shutter)
                if frame:
                    self.d.rectangle((x - 2, y - 2, x + w + 2, y + h + 2), fill=frame)
                col = warm if on else glass
                self.d.rectangle((x, y, x + w, y + h), fill=col)
                if arch:
                    self.d.ellipse((x, y - w // 2, x + w, y + w // 2), fill=col)
                if on:
                    self.g.rectangle((x, y - (w // 2 if arch else 0), x + w, y + h), fill=int(rng.uniform(150, 240)))

    def save(self):
        n = np.zeros((512, 512, 4), np.uint8)
        n[..., 0] = n[..., 1] = n[..., 3] = 128
        n[..., 2] = np.array(self.glow)
        self.diff.convert('RGBA').save(OUT / f'{self.name}_diffuse.dds', pixel_format='DXT5')
        Image.fromarray(n).save(OUT / f'{self.name}_normal.dds', pixel_format='DXT5')
        self.spec.save(OUT / f'{self.name}_specular.dds', pixel_format='DXT5')
        self.diff.save(OUT / f'{self.name}_atlas.png')


def blobs(draw, x, y, w, h, count, size, cols):
    for _ in range(count):
        a, b, r = x + rng.integers(0, w), y + rng.integers(0, h), rng.integers(*size)
        draw.ellipse((a - r, b - r, a + r, b + r), fill=cols[rng.integers(len(cols))])


GREEN = [(84, 108, 58), (98, 122, 66), (72, 94, 52)]


def paluush():
    t = Atlas('paluush_city')
    warm, dark = (250, 206, 126), (74, 62, 52)
    t.cell(0, (206, 190, 156), 7); t.windows(0, 7, 4, (6, 13), dark, .25, warm, True, None, (96, 116, 88))
    t.cell(1, (186, 146, 100), 7); t.windows(1, 7, 4, (6, 13), dark, .25, warm, True, None, (110, 78, 54))
    x, y = t.cell(2, (206, 194, 166), 7)                                    # timber frame
    for k in range(0, 129, 32):
        t.d.line((x, y + min(k, 126), x + 127, y + min(k, 126)), fill=(98, 70, 48), width=4)
        t.d.line((x + min(k, 126), y, x + min(k, 126), y + 127), fill=(98, 70, 48), width=4)
    for k in range(0, 128, 64):
        t.d.line((x + k, y + 31, x + k + 31, y), fill=(98, 70, 48), width=3)
        t.d.line((x + k + 32, y + 95, x + k + 63, y + 64), fill=(98, 70, 48), width=3)
    t.windows(2, 4, 4, (11, 13), dark, .4, warm)
    x, y = t.cell(3, (214, 200, 172), 3)                                    # palazzo
    for k in range(0, 128, 42):
        t.d.rectangle((x, y + k, x + 127, y + k + 4), fill=(236, 226, 202))
    t.windows(3, 7, 3, (7, 16), dark, .3, warm, True, (238, 230, 208))
    t.cell(4, (224, 210, 180), 3); t.windows(4, 4, 1, (20, 74), (96, 74, 56), .75, (214, 164, 104), True)
    t.cell(5, (212, 200, 172), 7); t.windows(5, 4, 1, (10, 30), dark, .4, warm, True)
    x, y = t.cell(6, (182, 116, 82), 6)                                     # brick bell tower
    for k in range(0, 128, 32):
        t.d.rectangle((x, y + k, x + 127, y + k + 4), fill=(226, 212, 184))
    t.windows(6, 2, 4, (12, 15), dark, .4, warm, True)
    x, y = t.cell(7, (236, 230, 214), 2)                                    # banded marble
    for k in range(0, 128, 16):
        t.d.rectangle((x, y + k, x + 127, y + k + 4), fill=(108, 138, 116))
    t.windows(7, 4, 2, (12, 30), (70, 84, 104), .7, (240, 196, 128), True, (222, 190, 178))
    for i, col in ((8, (162, 98, 70)), (9, (140, 92, 70)), (10, (156, 136, 92))):
        x, y = t.cell(i, col, 9)
        for k in range(0, 128, 8 if i < 10 else 14):                        # tiles run down the slope
            seg = (x + k, y, x + k, y + 127) if i < 10 else (x, y + k, x + 127, y + k)
            t.d.line(seg, fill=tuple(int(v * .8) for v in col), width=2)
    x, y = t.cell(11, (158, 88, 62), 7)                                     # ribbed dome
    for k in (0, 124):
        t.d.rectangle((x + k, y, x + k + 6, y + 127), fill=(240, 232, 214))
    x, y = t.cell(12, (120, 138, 78), 6)                                    # orchard
    for a in range(12, 128, 21):
        for b in range(12, 128, 21):
            blobs(t.d, x + a - 1, y + b - 1, 3, 3, 1, (6, 9), GREEN)
    x, y = t.cell(13, (204, 186, 154), 5)                                   # herringbone piazza
    for k in range(0, 128, 32):
        t.d.line((x, y + k, x + 127, y + k), fill=(236, 226, 204), width=3)
        t.d.line((x + k, y, x + k, y + 127), fill=(236, 226, 204), width=3)
    x, y = t.cell(14, (128, 96, 66), 6)                                     # vegetable beds
    for k in range(4, 128, 14):
        t.d.rectangle((x + 4, y + k, x + 123, y + k + 7), fill=[(104, 134, 62), (128, 150, 74), (222, 134, 58)][k // 14 % 3])
    t.cell(15, (240, 234, 218), 2)
    t.save()


def katzen():
    t = Atlas('katzen_city')
    warm, dark = (244, 200, 122), (38, 42, 44)

    def streaks(x, y, n=26):
        for _ in range(n):
            a, b = x + int(rng.integers(0, 127)), y + int(rng.integers(0, 70))
            v = int(rng.integers(92, 112))
            t.d.line((a, b, a, b + int(rng.integers(14, 56))), fill=(v, v, v - 4), width=1)

    x, y = t.cell(0, (142, 142, 136), 5); streaks(x, y); t.windows(0, 7, 9, (9, 4), dark, .22, warm)
    x, y = t.cell(1, (84, 92, 84), 5); streaks(x, y, 14); t.windows(1, 5, 9, (14, 4), dark, .2, warm)
    x, y = t.cell(2, (164, 150, 124), 5); streaks(x, y); t.windows(2, 9, 8, (6, 7), dark, .3, warm)
    x, y = t.cell(3, (128, 130, 122), 5); streaks(x, y, 18)                 # embrasures
    t.d.rectangle((x, y + 22, x + 127, y + 54), fill=(92, 94, 88))
    t.d.rectangle((x, y + 29, x + 127, y + 47), fill=(22, 24, 26))
    x, y = t.cell(4, (92, 98, 94), 3, (60, 70))                             # armour plate
    for k in range(0, 128, 32):
        t.d.line((x, y + k, x + 127, y + k), fill=(66, 70, 68), width=2)
        t.d.line((x + k, y, x + k, y + 127), fill=(66, 70, 68), width=2)
    x, y = t.cell(5, (122, 126, 106), 4); t.windows(5, 6, 1, (9, 26), dark, .35, warm)
    x, y = t.cell(6, (104, 112, 82), 3)                                     # camouflage
    blobs(t.d, x + 14, y + 14, 100, 100, 12, (8, 15), [(76, 84, 60), (134, 124, 92), (58, 64, 54)])
    x, y = t.cell(7, (132, 132, 126), 4)                                    # blast doors over a hazard strip
    t.windows(7, 3, 1, (26, 70), (74, 80, 78), 0, warm, False, (100, 102, 98))
    for k in range(0, 128, 16):
        t.d.polygon([(x + k, y + 127), (x + k + 7, y + 127), (x + k + 14, y + 114), (x + k + 7, y + 114)], fill=(206, 168, 52))
    for i, base in ((8, (130, 130, 124)), (9, (104, 108, 92)), (10, (82, 86, 80))):
        x, y = t.cell(i, base, 5)
        t.d.rectangle((x, y, x + 127, y + 127), outline=tuple(int(v * 1.22) for v in base), width=8)
        for _ in range(5):
            a, b = x + int(rng.integers(18, 90)), y + int(rng.integers(18, 90))
            t.d.rectangle((a, b, a + 16, b + 14), fill=(84, 88, 84), outline=(158, 158, 150))
        if i == 9:
            t.d.ellipse((x + 26, y + 26, x + 102, y + 102), outline=(222, 214, 180), width=5)
            t.d.line((x + 64, y + 40, x + 64, y + 88), fill=(222, 214, 180), width=5)
            t.d.line((x + 40, y + 64, x + 88, y + 64), fill=(222, 214, 180), width=5)
    x, y = t.cell(11, (146, 126, 92), 7)                                    # sandbags
    for k in range(0, 128, 16):
        t.d.line((x, y + k, x + 127, y + k), fill=(108, 92, 66), width=3)
    t.cell(12, (102, 112, 70), 8)                                           # grassed berm
    x, y = t.cell(13, (98, 106, 76), 3)
    blobs(t.d, x + 14, y + 14, 100, 100, 14, (8, 15), [(72, 80, 56), (128, 118, 86), (56, 62, 52)])
    t.cell(14, (52, 60, 44), 3, (70, 80))                                   # gun metal
    x, y = t.cell(15, (226, 44, 34))
    t.g.rectangle((x, y, x + 127, y + 127), fill=255)                       # warning beacon
    t.save()


# ---------------------------------------------------------------- ground tiles
yy, xx = np.mgrid[:512, :512]


def noise(sigma, amp):
    a = gaussian_filter(rng.standard_normal((512, 512)), sigma, mode='wrap')
    return a / a.std() * amp


def finish(name, img):
    a = (np.array(img).astype(float) + noise(1, 4)[..., None] + noise(24, 5)[..., None]).clip(0, 255).astype(np.uint8)
    # Relief from brightness, with the gloss and specular levels of the original city tile in the alphas.
    h = gaussian_filter(a.mean(2).astype(float), 1, mode='wrap')
    gx, gy = [(np.roll(h, 1, ax) - np.roll(h, -1, ax)) * .012 for ax in (1, 0)]
    nn = np.dstack([gx, -gy, np.ones_like(gx)])
    nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    full = np.ones((512, 512, 1))
    Image.fromarray(np.dstack([nn * 127 + 128, full * 70]).clip(0, 255).astype(np.uint8)).save(OUT / f'{name}_normal.png')
    Image.fromarray(np.dstack([a, full * 80]).astype(np.uint8)).save(OUT / f'{name}.png')
    return a


def paluush_ground():
    """Crooked lanes between gardens, orchards and tiled roofs."""
    n = 95
    pts = rng.uniform(0, 512, (n, 2))
    best, second, idx = np.full((512, 512), 1e9), np.full((512, 512), 1e9), np.zeros((512, 512), int)
    for i, (x, y) in enumerate(pts):
        dx, dy = [np.minimum(abs(a - b), 512 - abs(a - b)) for a, b in ((xx, x), (yy, y))]
        q = np.hypot(dx, dy)
        second = np.where(q < best, best, np.minimum(second, q))
        idx = np.where(q < best, i, idx)
        best = np.minimum(best, q)
    pal = np.array([(118, 132, 82), (132, 142, 90), (178, 160, 126), (106, 122, 74), (168, 148, 112)])
    img = Image.fromarray(pal[rng.integers(0, 5, n)][idx].astype(np.uint8))
    d = ImageDraw.Draw(img)
    for x, y in pts:
        k = rng.random()
        if k < .35:
            blobs(d, int(x) - 14, int(y) - 14, 28, 28, 14, (2, 5), GREEN)
        elif k < .55:
            for r in range(-12, 13, 5):
                d.rectangle((x - 13, y + r, x + 13, y + r + 2), fill=(112, 88, 60))
        else:
            for _ in range(4):
                a, b, w, h = x + rng.integers(-16, 8), y + rng.integers(-16, 8), rng.integers(7, 13), rng.integers(6, 10)
                d.rectangle((a + 2, b + 2, a + w + 2, b + h + 2), fill=(96, 84, 66))
                d.rectangle((a, b, a + w, b + h), fill=(166, 100, 70))
                d.rectangle((a, b, a + w, b + h / 2), fill=(188, 118, 82))
    a = np.array(img)
    edge = second - best
    a[edge < 5] = (188, 170, 138)
    a[(edge >= 5) & (edge < 6.5)] = (142, 124, 98)
    return finish('paluush_tile', a)


def katzen_ground():
    """Concrete hardstands, camouflaged halls, revetments and a patrol road."""
    img = Image.new('RGB', (512, 512), (118, 118, 112))
    d = ImageDraw.Draw(img)
    for k in range(0, 512, 32):
        d.line((k, 0, k, 511), fill=(104, 104, 98)); d.line((0, k, 511, k), fill=(104, 104, 98))
    for i in range(8):
        for j in range(8):
            l, t = i * 64 + 7, j * 64 + 7
            r, b, k = l + 50, t + 50, rng.random()
            if k < .16:                                                     # earth berm around a gun pit
                d.rectangle((l, t, r, b), fill=(100, 110, 70))
                d.ellipse((l + 8, t + 8, r - 8, b - 8), fill=(146, 128, 94))
                d.ellipse((l + 14, t + 14, r - 14, b - 14), fill=(96, 98, 92))
            elif k < .3:
                d.rectangle((l, t, r, b), fill=(98, 100, 98))
                for y in range(t + 6, b - 8, 12):
                    for x in range(l + 5, r - 6, 8):
                        if rng.random() < .7:
                            d.rectangle((x, y, x + 3, y + 7), fill=(82, 90, 64))
            elif k < .4:
                d.rectangle((l, t, r, b), fill=(98, 108, 72)); blobs(d, l + 5, t + 5, 40, 40, 14, (2, 5), GREEN)
            else:
                m = int(rng.integers(18, 32))
                for a in ((l, t, l + m, t + 22), (l + m + 4, t, r, t + 22), (l, t + 27, r - m, b), (r - m + 4, t + 27, r, b)):
                    c = [(128, 128, 120), (96, 100, 94), (88, 98, 66), (146, 136, 112)][rng.integers(4)]
                    d.rectangle((a[0] + 2, a[1] + 2, a[2] + 2, a[3] + 2), fill=(70, 72, 70))
                    d.rectangle(a, fill=c, outline=tuple(int(v * 1.15) for v in c))
    for v in (0, 256):
        for o in range(-4, 5):
            col = (190, 162, 70) if o == 0 else (82, 84, 84)
            d.line(((v + o) % 512, 0, (v + o) % 512, 511), fill=col)
            d.line((0, (v + o) % 512, 511, (v + o) % 512), fill=col)
    return finish('katzen_tile', img)


paluush()
katzen()
new = {'paluush': paluush_ground(), 'katzen': katzen_ground()}

# ---------------------------------------------------------------- previews on real cities of each people
atlas = np.array(Image.open(ROOT / 'map/terrain/atlas0.dds').convert('RGBA'))
cmap = np.array(Image.open(ROOT / 'map/terrain/colormap_rgb_cityemissivemask_a.dds').convert('RGBA'))
terr = np.array(Image.open(ROOT / 'map/terrain.bmp'))
species = np.load(OUT / 'species.npz')['species']
urb = np.isin(terr, (13, 23, 24))
dist = np.floor(distance_transform_edt(urb)).astype(int)
index = {0: 1, 1: 4, 2: 3, 3: 9, 4: 5, 5: 0, 6: 11, 7: 12, 8: 14, 9: 6, 10: 13, 11: 11, 12: 8, 13: 10, 23: 10, 24: 10, 16: 11, 17: 2,
         18: 7, 19: 0, 20: 7, 21: 4, 22: 5, 27: 7}


def overlay(c, o):
    c, o = c / 255., o / 255.
    res = np.where(o < .5, 2 * o * c, 1 - 2 * (1 - o) * (1 - c))
    return (((c ** 2.2) * .25 + (res ** 2.2) * .75) ** (1 / 2.2) * 255).clip(0, 255)


for name, sp, (cx, cy), (W, H), tone, density in (('paluush', 15, (1010, 2636), (48, 36), (130, 124, 112), 1.),
                                                 ('katzen', 1, (3036, 2051), (96, 72), (112, 114, 112), .9)):
    x0, y0 = cx - W // 2, cy - H // 2
    res = 1536 // W
    gy, gx = np.mgrid[:H * res, :W * res] / res
    my, mx = (gy + y0).astype(int), (gx + x0).astype(int)
    ty, tx = [((g + o) * 512 / 24).astype(int) % 512 for g, o in ((gy, y0), (gx, x0))]
    tid = np.vectorize(lambda v: index.get(v, 1))(terr[my, mx])
    for tag in ('old', 'new'):
        img = np.zeros((*my.shape, 3))
        for t in np.unique(tid):
            m = tid == t
            src = new[name] if tag == 'new' and t == 10 else atlas[t // 4 * 512:, t % 4 * 512:, :3]
            img[m] = src[ty[m], tx[m]]
        tint = cmap[my // 2, mx // 2, :3].astype(float)
        if tag == 'new':
            tint[tid == 10] = tone
        Image.fromarray(overlay(img, tint).astype(np.uint8)).save(OUT / f'ground_{name}_{tag}.png')
    place = [(x - x0, y - y0, int(dist[y, x])) for y in range(y0, y0 + H, 2) for x in range(x0, x0 + W, 2)
             if urb[y, x] and species[y, x] == sp and rng.random() < density]
    (OUT / f'placement_{name}.json').write_text(json.dumps({'w': W, 'h': H, 'place': place}))
    print(name, 'instances', len(place), 'by distance', dict(zip(*[v.tolist() for v in np.unique([p[2] for p in place], return_counts=True)])))
