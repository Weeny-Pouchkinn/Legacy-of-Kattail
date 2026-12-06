"""Generates the OLC allocation donut-chart sprites (PNG) in gfx/interface/olc/.

Each colour strip has FRAMES + 1 frames; frame k is a wedge from 12 o'clock clockwise covering
k / FRAMES of the ring. Layers are stacked in the GUI so the wedges add up to a pie chart.
Run from the mod root: python modding_documentation/agent_memory/plans/olc-space-logistics/gen_pie_sprites.py
"""
from PIL import Image, ImageDraw, ImageFilter

SIZE = 128          # frame size in pixels
SS = 4              # supersampling factor
FRAMES = 50         # matches constant lok_olc.pie_frames
OUTER = 0.47        # ring radii as a fraction of SIZE
INNER = 0.27
OUT = 'gfx/interface/olc/'

COLOURS = {
    'spy': (58, 134, 255),      # blue
    'gps': (64, 186, 96),       # green
    'relay': (247, 206, 54),    # yellow
    'interceptor': (226, 64, 52),  # red
    'solar': (195, 176, 145),   # tan (text colour code L)
    'colony': (160, 90, 210),   # purple
    'upgrade': (247, 140, 32),  # orange
    'transport': (40, 190, 190),  # teal
    'unused': (112, 116, 124),  # grey
}

def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)

def ring_mask(fraction):
    """Supersampled L mask of a ring wedge covering `fraction` of the circle."""
    big = SIZE * SS
    m = Image.new('L', (big, big), 0)
    d = ImageDraw.Draw(m)
    c = big / 2
    ro, ri = OUTER * big, INNER * big
    box = [c - ro, c - ro, c + ro, c + ro]
    if fraction >= 0.9999:
        d.ellipse(box, fill=255)
    elif fraction > 0:
        d.pieslice(box, -90, -90 + 360 * fraction, fill=255)
    d.ellipse([c - ri, c - ri, c + ri, c + ri], fill=0)
    return m

def gradient(colour):
    """Supersampled RGB fill: lighter at the top, darker at the bottom."""
    big = SIZE * SS
    g = Image.new('RGB', (big, big))
    px = g.load()
    for y in range(big):
        f = 1.18 - 0.36 * (y / big)
        row = shade(colour, f)
        for x in range(big):
            px[x, y] = row
    return g

def frame(colour, fraction):
    big = SIZE * SS
    img = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    img.paste(gradient(colour), (0, 0), ring_mask(fraction))
    return img.resize((SIZE, SIZE), Image.LANCZOS)

def strip(name, colour):
    s = Image.new('RGBA', (SIZE * (FRAMES + 1), SIZE), (0, 0, 0, 0))
    fill = gradient(colour)  # reuse: build per frame mask only
    big = SIZE * SS
    for k in range(FRAMES + 1):
        img = Image.new('RGBA', (big, big), (0, 0, 0, 0))
        img.paste(fill, (0, 0), ring_mask(k / FRAMES))
        s.paste(img.resize((SIZE, SIZE), Image.LANCZOS), (k * SIZE, 0))
    s.save(OUT + 'lok_olc_pie_%s.png' % name)

def base():
    frame(COLOURS['unused'], 1.0).save(OUT + 'lok_olc_pie_base.png')

def rim():
    """Overlay: dark outer/inner outlines, a soft shadow inside the hole and a top highlight."""
    big = SIZE * SS
    c = big / 2
    ro, ri = OUTER * big, INNER * big
    img = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = 2 * SS
    d.ellipse([c - ro, c - ro, c + ro, c + ro], outline=(18, 20, 24, 255), width=w)
    d.ellipse([c - ri, c - ri, c + ri, c + ri], outline=(18, 20, 24, 255), width=w)
    hl = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    r2 = ro - 3 * SS
    hd.arc([c - r2, c - r2, c + r2, c + r2], 200, 340, fill=(255, 255, 255, 70), width=3 * SS)
    hl = hl.filter(ImageFilter.GaussianBlur(SS))
    img = Image.alpha_composite(img, hl)
    img.resize((SIZE, SIZE), Image.LANCZOS).save(OUT + 'lok_olc_pie_rim.png')

def swatches():
    n = 16
    # transport and solar are appended after unused so existing swatch frames keep their numbers
    order = ['spy', 'gps', 'relay', 'interceptor', 'colony', 'upgrade', 'unused', 'transport', 'solar']
    s = Image.new('RGBA', (n * len(order), n), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    for i, k in enumerate(order):
        x = i * n
        d.rounded_rectangle([x + 1, 1, x + n - 2, n - 2], radius=3, fill=COLOURS[k] + (255,),
                            outline=(18, 20, 24, 255))
    s.save(OUT + 'lok_olc_pie_swatches.png')

if __name__ == '__main__':
    for k in ['spy', 'gps', 'relay', 'interceptor', 'solar', 'colony', 'upgrade', 'transport']:
        strip(k, COLOURS[k])
    base()
    rim()
    swatches()
    print('done')
