"""Schematic preview of interface/lok_olc.gui (boxes only; no fonts or engine rendering).
Usage (mod root): python preview_gui.py <window_name> <out.png>"""
import re, sys, os
from PIL import Image, ImageDraw

GAME = r'C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV'
gui = open('interface/lok_olc.gui', encoding='utf-8').read()
gui = re.sub(r'#[^\n]*', '', gui)

def sprite_size(name):
    for d in ['interface', os.path.join(GAME, 'interface')]:
        for f in os.listdir(d):
            if not f.endswith('.gfx'):
                continue
            t = open(os.path.join(d, f), encoding='utf-8', errors='replace').read()
            m = re.search(r'name\s*=\s*"%s"(.*?)\}' % re.escape(name), t, re.S)
            if m:
                tf = re.search(r'texture[Ff]ile\s*=\s*"([^"]+)"', m.group(1)).group(1).replace('//', '/')
                n = re.search(r'noOfFrames\s*=\s*(\d+)', m.group(1))
                for base in ['.', GAME]:
                    p = os.path.join(base, tf)
                    if os.path.exists(p):
                        w, h = Image.open(p).size
                        return w // (int(n.group(1)) if n else 1), h
    return 30, 30

def parse_block(t, i):
    """Return (items, end) for the block whose '{' is at i."""
    items = []; depth = 0; j = i
    while True:
        if t[j] == '{': depth += 1
        elif t[j] == '}':
            depth -= 1
            if depth == 0: return j
        j += 1

def walk(t, x0, y0, draw, depth=0):
    for m in re.finditer(r'(\w+Type)\s*=\s*\{', t):
        pass
    i = 0
    while True:
        m = re.compile(r'(containerWindowType|instantTextBoxType|iconType|buttonType|gridBoxType)\s*=\s*\{').search(t, i)
        if not m: break
        start = t.index('{', m.start()); end = parse_block(t, start)
        body = t[start + 1:end]
        inner = re.sub(r'\{[^{}]*\}', lambda mm: mm.group(0) if 'x =' in mm.group(0) or 'width' in mm.group(0) else '', body)
        top = body
        # strip nested type blocks for own attributes
        own = re.sub(r'(containerWindowType|instantTextBoxType|iconType|buttonType|gridBoxType)\s*=\s*\{.*', '', body, flags=re.S)
        name = re.search(r'name\s*=\s*"([^"]+)"', own); name = name.group(1) if name else '?'
        pos = re.search(r'position\s*=\s*\{\s*x\s*=\s*(-?\d+)\s*y\s*=\s*(-?\d+)', own)
        x, y = (int(pos.group(1)), int(pos.group(2))) if pos else (0, 0)
        ax, ay = x0 + x, y0 + y
        kind = m.group(1)
        if kind == 'containerWindowType':
            sz = re.search(r'size\s*=\s*\{\s*width\s*=\s*(\d+)\s*height\s*=\s*(\d+)', own)
            if sz: draw.rectangle([ax, ay, ax + int(sz.group(1)), ay + int(sz.group(2))], outline=(80, 80, 200))
            walk(body[len(own):], ax, ay, draw, depth + 1)
        else:
            if kind == 'instantTextBoxType':
                w = int(re.search(r'maxWidth\s*=\s*(\d+)', own).group(1)); h = int(re.search(r'maxHeight\s*=\s*(\d+)', own).group(1))
                col = (200, 200, 200)
            elif kind == 'gridBoxType':
                sz = re.search(r'size\s*=\s*\{\s*width\s*=\s*(\d+)\s*height\s*=\s*(\d+)', own)
                w, h = int(sz.group(1)), int(sz.group(2)); col = (120, 200, 120)
            else:
                sp = re.search(r'(?:spriteType|quadTextureSprite)\s*=\s*"([^"]+)"', own).group(1)
                w, h = sprite_size(sp)
                sc = re.search(r'scale\s*=\s*([\d.]+)', own)
                if sc: w, h = int(w * float(sc.group(1))), int(h * float(sc.group(1)))
                col = (230, 160, 60) if kind == 'buttonType' else (200, 90, 200)
            if 'UPPER_RIGHT' in own: ax = x0 + 900 + x
            draw.rectangle([ax, ay, ax + w, ay + h], outline=col)
            draw.text((ax + 2, ay + 1), name.replace('lok_olc_', '')[:max(3, w // 6)], fill=col)
        i = end + 1

win = sys.argv[1]
m = re.search(r'containerWindowType\s*=\s*\{\s*name\s*=\s*"%s"' % win, gui)
start = gui.index('{', m.start()); end = parse_block(gui, start)
body = gui[start + 1:end]
sz = re.search(r'size\s*=\s*\{\s*width\s*=\s*(\d+)\s*height\s*=\s*(\d+)', body)
W, H = int(sz.group(1)), int(sz.group(2))
img = Image.new('RGB', (W + 20, H + 20), (25, 27, 32))
d = ImageDraw.Draw(img)
d.rectangle([0, 0, W, H], outline=(255, 255, 255))
own_end = re.search(r'(containerWindowType|instantTextBoxType|iconType|buttonType|gridBoxType)\s*=\s*\{', body).start()
walk(body[own_end:], 0, 0, d)
img.save(sys.argv[2])
print('saved', W, H)
