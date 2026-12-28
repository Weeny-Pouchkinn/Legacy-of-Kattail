"""Prototype textures for modern cities. Procedural drawing only. Writes to agent_tools/output/modern_cities."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import distance_transform_edt, gaussian_filter, label

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'agent_tools/output/modern_cities'
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- building atlas, 4x4 cells of 128
C = 128
diff = Image.new('RGB', (512, 512), (128, 128, 128))
glow = Image.new('L', (512, 512), 0)
spec = Image.new('RGBA', (512, 512), (0, 30, 0, 40))


def cell(i, base, cols=0, rows=0, glass=None, pad=(2, 2), lit=.35, s=(30, 40)):
    x0, y0 = i % 4 * C, i // 4 * C
    d, g, p = ImageDraw.Draw(diff), ImageDraw.Draw(glow), ImageDraw.Draw(spec)
    box = (x0, y0, x0 + C - 1, y0 + C - 1)
    d.rectangle(box, fill=base)
    p.rectangle(box, fill=(0, s[0], 0, s[1]))
    for r in range(rows):
        for c in range(cols):
            a = (x0 + c * C // cols + pad[0], y0 + r * C // rows + pad[1],
                 x0 + (c + 1) * C // cols - 1, y0 + (r + 1) * C // rows - 1)
            shade = rng.uniform(.8, 1.2) * (1.15 - .3 * r / rows)
            on = rng.random() < lit
            d.rectangle(a, fill=(236, 204, 146) if on else tuple(int(min(255, v * shade)) for v in glass))
            if on:
                g.rectangle(a, fill=int(rng.uniform(110, 230)))
    return d, x0, y0


cell(0, (176, 192, 202), 12, 26, (84, 122, 148), (1, 1), .2, (90, 110))     # blue curtain wall
cell(1, (70, 78, 86), 10, 26, (52, 66, 80), (1, 1), .2, (90, 110))          # dark curtain wall
cell(2, (206, 204, 198), 1, 14, (74, 92, 106), (0, 4), 0, (40, 60))         # ribbon window office
cell(3, (214, 208, 198), 10, 12, (92, 104, 114), (4, 4), .4)                # white residential
cell(4, (168, 120, 96), 8, 8, (76, 84, 92), (5, 5), .4)                     # brick block
cell(5, (222, 218, 208), 5, 2, (96, 106, 114), (10, 18), .4)                # rendered house
cell(6, (172, 178, 182), 24, 1, (156, 162, 168), (1, 0), 0)                 # ribbed warehouse
cell(7, (196, 194, 188), 8, 2, (70, 94, 110), (3, 12), .7, (60, 80))        # retail podium
g = ImageDraw.Draw(glow)
for r in range(14):                                                        # lit office floors
    for c in range(9):
        if rng.random() < .4:
            a = (256 + c * 14, r * C // 14 + 4, 267 + c * 14, (r + 1) * C // 14 - 1)
            g.rectangle(a, fill=190)
            ImageDraw.Draw(diff).rectangle(a, fill=(236, 204, 146))


def roof(i, base, kind):
    d, x, y = cell(i, base)
    d.rectangle((x, y, x + 127, y + 127), outline=tuple(int(v * 1.15) if v < 220 else 255 for v in base), width=5)
    if kind == 'hvac':
        for _ in range(9):
            a, b, w, h = x + rng.integers(14, 90), y + rng.integers(14, 90), rng.integers(10, 24), rng.integers(8, 20)
            d.rectangle((a + 3, b + 3, a + w + 3, b + h + 3), fill=(78, 80, 82))
            d.rectangle((a, b, a + w, b + h), fill=(196, 198, 198))
    if kind == 'garden':
        for _ in range(60):
            a, b, r = x + rng.integers(12, 112), y + rng.integers(12, 112), rng.integers(3, 8)
            d.ellipse((a - r, b - r, a + r, b + r), fill=(int(rng.integers(66, 96)), int(rng.integers(100, 130)), 62))
    if kind == 'solar':
        for r in range(6):
            for c in range(3):
                d.rectangle((x + 12 + c * 36, y + 10 + r * 19, x + 42 + c * 36, y + 23 + r * 19), fill=(40, 58, 92))
    if kind == 'pad':
        d.ellipse((x + 24, y + 24, x + 104, y + 104), outline=(236, 232, 214), width=5)
        for a in ((50, 44, 56, 84), (72, 44, 78, 84), (50, 61, 78, 67)):
            d.rectangle((x + a[0], y + a[1], x + a[2], y + a[3]), fill=(236, 232, 214))


roof(8, (142, 144, 144), 'hvac')
roof(9, (122, 138, 96), 'garden')
roof(10, (176, 178, 176), 'hvac')
roof(11, (152, 154, 154), 'solar')
for i, col in ((12, (92, 94, 100)), (13, (122, 88, 74))):                   # pitched roofs
    d, x, y = cell(i, col)
    for k in range(0, 128, 8):
        d.line((x, y + k, x + 127, y + k), fill=tuple(int(v * .84) for v in col), width=2)
roof(14, (112, 116, 120), 'pad')
cell(15, (214, 218, 222), s=(90, 110))                                      # white metal, spires

n = np.zeros((512, 512, 4), np.uint8)
n[..., 0] = n[..., 1] = 128
n[..., 2] = np.array(glow)                                                  # blue = night glow
n[..., 3] = 128
diff.convert('RGBA').save(OUT / 'modern_city_diffuse.dds', pixel_format='DXT5')
Image.fromarray(n).save(OUT / 'modern_city_normal.dds', pixel_format='DXT5')
spec.save(OUT / 'modern_city_specular.dds', pixel_format='DXT5')
diff.save(OUT / 'modern_city_atlas.png')
glow.save(OUT / 'modern_city_glow.png')

# ---------------------------------------------------------------- ground tiles, 512 seamless


def noise(sigma, amp):
    a = gaussian_filter(rng.standard_normal((512, 512)), sigma, mode='wrap')
    return a / a.std() * amp


def finish(name, img, height, gloss, sp):
    a = np.array(img).astype(float) + noise(1, 3)[..., None] + noise(24, 5)[..., None]
    out = np.dstack([a.clip(0, 255), np.full((512, 512), gloss)]).astype(np.uint8)
    h = gaussian_filter(np.array(height).astype(float), .7, mode='wrap')
    gx, gy = [(np.roll(h, 1, ax) - np.roll(h, -1, ax)) * .012 for ax in (1, 0)]
    nn = np.dstack([gx, -gy, np.ones_like(gx)])
    nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    nrm = np.dstack([nn * 127 + 128, np.full((512, 512), sp)]).clip(0, 255).astype(np.uint8)
    Image.fromarray(out).save(OUT / f'{name}.png')
    Image.fromarray(nrm).save(OUT / f'{name}_normal.png')
    return out


def urban():
    img = Image.new('RGB', (512, 512), (104, 106, 108))
    hgt = Image.new('L', (512, 512), 0)
    d, h = ImageDraw.Draw(img), ImageDraw.Draw(hgt)
    # Uneven block grid whose seams close on the tile edge.
    xs = [0, 58, 104, 164, 208, 256, 318, 366, 414, 466, 512]
    ys = [0, 48, 110, 156, 212, 256, 304, 364, 410, 462, 512]
    roofs = [(142, 142, 138), (124, 126, 128), (164, 164, 160), (104, 108, 112), (138, 130, 120), (124, 100, 88)]
    for i in range(10):
        for j in range(10):
            l, r, t, b = xs[i] + (6 if i % 5 == 0 else 3), xs[i + 1] - 3, ys[j] + (6 if j % 5 == 0 else 3), ys[j + 1] - 3
            k = rng.random()
            if k < .11:                                                    # park
                d.rectangle((l, t, r, b), fill=(104, 122, 78))
                d.line((l, t, r, b), fill=(176, 170, 152), width=2)
                for _ in range(26):
                    x, y, q = rng.integers(l + 3, r - 3), rng.integers(t + 3, b - 3), rng.integers(2, 4)
                    d.ellipse((x - q, y - q, x + q, y + q), fill=(70, 92, 56))
                continue
            d.rectangle((l, t, r, b), fill=(122, 122, 117))
            if k < .22:                                                    # car park
                d.rectangle((l + 2, t + 2, r - 2, b - 2), fill=(92, 94, 98))
                for y in range(t + 6, b - 5, 8):
                    for x in range(l + 5, r - 5, 4):
                        if rng.random() < .6:
                            v = int(rng.integers(90, 235))
                            d.rectangle((x, y, x + 1, y + 3), fill=(v, v, v))
                continue
            nx, ny = max(1, (r - l) // 13), max(1, (b - t) // 13)
            for p in range(nx):
                for q in range(ny):
                    a = (l + 2 + p * (r - l) // nx, t + 2 + q * (b - t) // ny,
                         l - 1 + (p + 1) * (r - l) // nx, t - 1 + (q + 1) * (b - t) // ny)
                    if rng.random() < .1:
                        d.rectangle(a, fill=(110, 126, 84))
                        continue
                    d.rectangle((a[0] + 2, a[1] + 2, a[2] + 2, a[3] + 2), fill=(74, 76, 80))
                    d.rectangle(a, fill=roofs[rng.choice(6, p=[.24, .22, .2, .14, .12, .08])])
                    h.rectangle(a, fill=int(rng.integers(90, 230)))
                    if a[2] - a[0] > 11 and a[3] - a[1] > 11:
                        x, y = rng.integers(a[0] + 2, a[2] - 6), rng.integers(a[1] + 2, a[3] - 6)
                        d.rectangle((x, y, x + 4, y + 3), fill=(222, 224, 224))
    for v in (0, 256):                                                      # dual carriageways
        for u in (d.line,):
            for o in (-1, 0, 1):
                u((v + o, 0, v + o, 511), fill=(188, 184, 160) if o == 0 else (90, 92, 96))
                u((0, v + o, 511, v + o), fill=(188, 184, 160) if o == 0 else (90, 92, 96))
    return finish('urban_tile', img, hgt, 85, 70)


tiles = {'urban': urban()}

# ---------------------------------------------------------------- previews with the real shader overlay
atlas = np.array(Image.open(ROOT / 'map/terrain/atlas0.dds').convert('RGBA'))
old = {i: atlas[i // 4 * 512:i // 4 * 512 + 512, i % 4 * 512:i % 4 * 512 + 512, :3] for i in range(16)}
cmap = np.array(Image.open(ROOT / 'map/terrain/colormap_rgb_cityemissivemask_a.dds').convert('RGBA'))
terr = np.array(Image.open(ROOT / 'map/terrain.bmp'))
city = np.array(Image.open(ROOT / 'map/cities.bmp'))


def overlay(c, o):
    """GetOverlay from standardfuncsgfx.fxh at COLORMAP_OVERLAY_STRENGTH .75."""
    c, o = c / 255., o / 255.
    res = np.where(o < .5, 2 * o * c, 1 - 2 * (1 - o) * (1 - c))
    return (((c ** 2.2) * .25 + (res ** 2.2) * .75) ** (1 / 2.2) * 255).clip(0, 255)


urb = np.isin(terr, (13, 23, 24))
dist = np.floor(distance_transform_edt(urb)).astype(int)
W, H = 96, 72
# Busiest western-group city on the normal land map with countryside around it.
lab, count = label(urb & (city == 15))
sizes = np.bincount(lab.ravel())
target = min((i for i in range(1, count + 1) if sizes[i] > 700), key=lambda i: abs(sizes[i] - 1500))
cy, cx = [int(v.mean()) for v in np.nonzero(lab == target)]
x0, y0 = cx - W // 2, cy - H // 2
S = 512 / 24                                                                # TERRAIN_TILE_FREQ 128 over 3072 px
gy, gx = np.mgrid[:int(H * 16), :int(W * 16)] / 16.
my, mx = (gy + y0).astype(int), (gx + x0).astype(int)
ty, tx = ((gy + y0) * S).astype(int) % 512, ((gx + x0) * S).astype(int) % 512
index = {0: 1, 1: 4, 2: 3, 3: 9, 4: 5, 5: 0, 6: 11, 7: 12, 8: 14, 9: 6, 10: 13, 11: 11, 12: 8, 13: 10, 23: 10, 24: 10, 16: 11, 17: 2,
         18: 7, 19: 0, 20: 7, 21: 4, 22: 5, 27: 7}


def ground(new, neutral):
    tid = np.vectorize(lambda v: index.get(v, 1))(terr[y0:y0 + H, x0:x0 + W])[my - y0, mx - x0]
    img = np.zeros((*my.shape, 3))
    for t in np.unique(tid):
        src = tiles['urban'][..., :3] if new and t == 10 else old[t]
        img[tid == t] = src[ty[tid == t], tx[tid == t]]
    tint = cmap[my // 2, mx // 2, :3].astype(float)
    if neutral:
        tint[tid == 10] = (112, 114, 112)
    return Image.fromarray(overlay(img, tint).astype(np.uint8))


ground(False, False).save(OUT / 'ground_old.png')
ground(True, False).save(OUT / 'ground_new.png')
ground(True, True).save(OUT / 'ground_new_neutral.png')
place = [(x - x0, y - y0, int(dist[y, x])) for y in range(y0, y0 + H, 2) for x in range(x0, x0 + W, 2)
         if urb[y, x] and city[y, x] == 15 and rng.random() < .9]
(OUT / 'placement.json').write_text(json.dumps({'w': W, 'h': H, 'place': place}))
print('crop', x0, y0, 'city pixels', sizes[target], 'instances', len(place), 'deepest', max(p[2] for p in place))
sheet = Image.new('RGB', (1024, 1024))
for i, im in enumerate((old[10], tiles['urban'][..., :3])):
    t = np.tile(im, (2, 2, 1))
    sheet.paste(Image.fromarray(t).resize((512, 512)), (i * 512, 0))
    tint = np.broadcast_to(np.array((46, 67, 27)), t.shape)
    sheet.paste(Image.fromarray(overlay(t, tint).astype(np.uint8)).resize((512, 512)), (i * 512, 512))
sheet.save(OUT / 'tiles_compare.png')
