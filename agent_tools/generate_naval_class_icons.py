"""Relabel ship class icons with the mod's hull codes (FF, DD, CG, SSBN, CVN, BCV).

Vanilla silhouettes are kept, except the cruiser's Kirov hull (naval_cruiser_hull.png).
Only the letters are redrawn, by copying letters
from other vanilla or mod naval icons or from the pixel masks below.

Default: write icons and before/after sheets to agent_tools/output/naval_class_icons.
--install: also copy the icons into gfx/. Sources are read from vanilla, except
the ballistic submarine silhouettes, so reruns are repeatable.
"""
import argparse
import os
import shutil
import struct
from pathlib import Path

from PIL import Image, ImageDraw

MOD = Path(__file__).resolve().parent.parent
GAME = Path(os.environ.get(
    "HOI4_DIR", r"C:\Program Files (x86)\Steam\steamapps\common\Hearts of Iron IV"))
OUT = MOD / "agent_tools/output/naval_class_icons"
SMALL = "gfx/interface/counters/ships_small/onmap_%s.dds"
TEXT = "gfx/texticons/ship_%s_icon_small.dds"
FLEET = "gfx/interface/naviesview/navy_icon_%s.dds"
LARGE = "gfx/interface/navalcombat/ships/%s.dds"

SMALL_GLYPHS = {
    "F": ["###", "#..", "##.", "#..", "#.."],
    "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "G": [".##", "#..", "#.#", "#.#", ".##"],
    "S": [".##", "#..", ".#.", "..#", "##."],
    "B": ["##.", "#.#", "##.", "#.#", "##."],
    "N": ["#..#", "##.#", "#.##", "#..#", "#..#"],
}
# X is solid ink, x is a softened edge.
FLEET_GLYPHS = {
    "F": ["xXXXXX", "XXXXXX", "XX....", "XX....", "XXXXXx", "XXXXXx", "XX....", "XX....", "xX...."],
    "G": ["..xXXXx.", ".XXXXXXx", "xXx...x.", "xX......", "xX..xxxx", "xX..XXXX", "xXx...xX", ".XXXXXXX", "..xXXXx."],
    "N": ["xx...xx", "xXX..xX", "xXXx.xX", "xXxX.xX", "xX.XxxX", "xX.xXxX", "xX..XXX", "xX...XX", "xx...xx"],
}


def vanilla(rel):
    return Image.open(GAME / rel).convert("RGBA")


def clear(im, box):
    im.paste((0, 0, 0, 0), box)


def ink(rows, x0, y0):
    return {(x0 + x, y0 + y): c for y, r in enumerate(rows) for x, c in enumerate(r) if c != "."}


def small_text(im, text, x, fill, inverted):
    cells = {}
    for ch in text:
        cells.update(ink(SMALL_GLYPHS[ch], x, 1))
        x += len(SMALL_GLYPHS[ch][0]) + 1
    for px in range(im.width):
        for py in range(7):
            if (px, py) in cells:
                im.putpixel((px, py), fill)
                continue
            side = any((px + a, py + b) in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            diag = any((px + a, py + b) in cells for a in (-1, 1) for b in (-1, 1))
            if inverted and side:
                im.putpixel((px, py), (255, 255, 255, 255))
            elif not inverted and (side or diag):
                old = im.getpixel((px, py))
                if old[3] < 176:
                    im.putpixel((px, py), (0, 0, 0, 180 if side else 112))


def fleet_glyph(im, ch, x0):
    cells = ink(FLEET_GLYPHS[ch], x0, 3)
    for px in range(max(0, x0 - 2), min(im.width, x0 + 11)):
        for py in range(1, 14):
            c = cells.get((px, py))
            if c:
                im.putpixel((px, py), (0, 0, 0, 255) if c == "X" else (100, 100, 100, 255))
                continue
            near = sum((2 if a == 0 or b == 0 else 1) for a in (-1, 0, 1) for b in (-1, 0, 1)
                       if (a or b) and (px + a, py + b) in cells)
            if near:
                old = im.getpixel((px, py))
                alpha = min(235, 28 * near + 16)
                if old[3] < alpha:
                    im.putpixel((px, py), (240, 240, 240, alpha))


def stamp(im, glyph, pos):
    im.alpha_composite(glyph, pos)


def save(im, rel):
    """Write uncompressed A8R8G8B8 without mipmaps, the format of the sources."""
    head = struct.pack("<4s7I44x", b"DDS ", 124, 0x100F, im.height, im.width, im.width * 4, 0, 0)
    head += struct.pack("<2I4s5I", 32, 0x41, b"", 32, 0xFF0000, 0xFF00, 0xFF, 0xFF000000)
    head += struct.pack("<5I", 0x1000, 0, 0, 0, 0)
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(head + im.tobytes("raw", "BGRA"))
    assert Image.open(path).convert("RGBA").tobytes() == im.tobytes(), rel


def small_sets():
    """Yield (path pattern, name suffix, inverted) for the three 30x12 sets."""
    return ((SMALL, "", False), (SMALL, "_inverted", True), (TEXT, "", False))


def build():
    made = []

    def done(im, src, dst):
        save(im, dst)
        made.append((src, dst))

    for pat, suffix, inv in small_sets():
        for name, text in (("destroyer", "FF"), ("light_cruiser", "DD")):
            rel = pat % (name + suffix)
            im = vanilla(rel)
            fill = im.getpixel((1, 3))
            clear(im, (0, 0, 9, 7))
            small_text(im, text, 1, fill, inv)
            done(im, rel, rel)
        rel = pat % ("heavy_cruiser" + suffix)
        im = vanilla(rel)
        fill = im.getpixel((1, 3))
        clear(im, (4, 0, 9, 6))
        clear(im, (4, 6, 7, 7))
        small_text(im, "G", 5, fill, inv)
        done(im, rel, rel)
        rel = pat % ("submarine" + suffix)
        sub = vanilla(rel)
        fill = sub.getpixel((1, 2))
        clear(sub, (0, 0, 9, 7))
        im = Image.new("RGBA", sub.size)
        im.paste(sub.crop((0, 0, 25, 12)), (5, 0))
        small_text(im, "SSBN", 1, fill, inv)
        done(im, rel, pat % ("ballistic_submarine" + suffix))

    im = vanilla(FLEET % "destroyer")
    clear(im, (0, 0, 22, 14))
    fleet_glyph(im, "F", 3)
    fleet_glyph(im, "F", 11)
    done(im, FLEET % "destroyer", FLEET % "destroyer")
    im = vanilla(FLEET % "light_cruiser")
    clear(im, (0, 0, 22, 13))
    im.paste(vanilla(FLEET % "destroyer").crop((0, 0, 22, 13)), (0, 0))
    done(im, FLEET % "light_cruiser", FLEET % "light_cruiser")
    im = vanilla(FLEET % "heavy_cruiser")
    clear(im, (10, 0, 20, 13))
    fleet_glyph(im, "G", 11)
    done(im, FLEET % "heavy_cruiser", FLEET % "heavy_cruiser")
    im = vanilla(FLEET % "submarine")
    im.paste(vanilla(FLEET % "sh_battleship").crop((26, 0, 36, 13)), (17, 0))
    fleet_glyph(im, "N", 26)
    done(im, FLEET % "submarine", FLEET % "ballistic_submarine")

    # G is the vanilla C with its lower right closed and a crossbar added.
    g = vanilla(LARGE % "heavy_cruiser").crop((64, 3, 71, 11))
    clear(g, (6, 0, 7, 8))
    for (x, y), (lum, alpha) in {
            (4, 3): (235, 250), (5, 3): (235, 240), (3, 4): (120, 255), (4, 4): (16, 255),
            (5, 4): (16, 255), (4, 5): (130, 255), (5, 5): (16, 255), (5, 6): (16, 255),
            (6, 3): (240, 120), (6, 4): (240, 140), (6, 5): (240, 140), (6, 6): (240, 140),
            (6, 7): (240, 90), (6, 1): (240, 110), (6, 2): (240, 110)}.items():
        g.putpixel((x, y), (lum, lum, lum, alpha))
    # Kirov hull from the Modern fleet silhouettes, without letters or numerals.
    hull = Image.open(MOD / "agent_tools/naval_cruiser_hull.png").convert("RGBA")
    unmarked = vanilla(LARGE % "heavy_cruiser")
    cg = Image.new("RGBA", (14, 8))
    cg.paste(unmarked.crop((64, 3, 71, 11)), (0, 0))
    cg.paste(g, (7, 0))
    for tier in ("", "_I", "_II", "_III", "_IV"):
        rel = LARGE % ("heavy_cruiser" + tier)
        im = hull.copy()
        for x in (64, 83):
            stamp(im, cg, (x, 0))
        marked = vanilla(rel)
        for y in range(9):
            for x in (*range(25), *range(im.width - 25, im.width)):
                if marked.getpixel((x, y)) != unmarked.getpixel((x, y)):
                    im.putpixel((x, y), marked.getpixel((x, y)))
        done(im, rel, rel)

    # N comes from the mod's own SSBN silhouette, B from vanilla BB.
    ssbn = Image.open(MOD / (LARGE % "ballistic_submarine")).convert("RGBA")
    n = ssbn.crop((49, 1, 57, 10))
    b = vanilla(LARGE % "battleship").crop((79, 3, 86, 11))
    plain = vanilla(LARGE % "carrier")
    for tier, dst in (("_I", "super_carrier_I"), ("_II", "super_carrier_II")):
        im = vanilla(LARGE % "modern_carrier")
        cv = plain.crop((64, 0, 76, 8))
        for x in (58, 83):
            clear(im, (x, 1, x + 20, 10))
            stamp(im, cv, (x, 1))
            stamp(im, n, (x + 11, 1))
        marked = vanilla(LARGE % ("carrier" + tier))
        for y in range(im.height):
            for x in (*range(25), *range(im.width - 25, im.width)):
                if marked.getpixel((x, y)) != plain.getpixel((x, y)):
                    im.putpixel((x, y), marked.getpixel((x, y)))
        done(im, LARGE % "modern_carrier", LARGE % dst)
    im = plain.copy()
    cv = im.crop((64, 0, 76, 9))
    clear(im, (64, 0, 76, 8))
    clear(im, (82, 0, 94, 8))
    for x in (60, 81):
        stamp(im, b, (x, 0))
        stamp(im, cv.crop((0, 0, 12, 8)), (x + 6, 0))
    done(im, LARGE % "carrier", LARGE % "hyper_carrier_I")
    return made


def sheet(made):
    zoom, cell_w, cell_h = 4, 700, 156
    pick = [m for m in made if not any(t in m[1] for t in ("cruiser_II", "cruiser_IV"))]
    im = Image.new("RGB", (cell_w * 2, cell_h * len(pick)), (62, 74, 84))
    d = ImageDraw.Draw(im)
    for i, (src, dst) in enumerate(pick):
        for col, path in enumerate((GAME / src, OUT / dst)):
            pic = Image.open(path).convert("RGBA")
            pic = pic.resize((pic.width * zoom, pic.height * zoom), Image.NEAREST)
            im.paste(pic, (col * cell_w + 6, i * cell_h + 16), pic)
            label = ("BEFORE  " if col == 0 else "AFTER  ") + path.name
            d.text((col * cell_w + 6, i * cell_h + 2), label, fill="white")
    im.save(OUT / "before_after.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--install", action="store_true", help="copy the icons into gfx/")
    ap.add_argument("--force", action="store_true", help="overwrite icons that differ")
    args = ap.parse_args()
    made = build()
    sheet(made)
    if args.install:
        clash = [rel for _, rel in made if (MOD / rel).exists()
                 and (MOD / rel).read_bytes() != (OUT / rel).read_bytes()]
        if clash and not args.force:
            raise SystemExit("Nothing installed. These differ from the generated icons:\n"
                             + "\n".join(clash) + "\nCheck who changed them, then use --force.")
        for _, rel in made:
            (MOD / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(OUT / rel, MOD / rel)
    print(f"{len(made)} icons {'installed' if args.install else 'written to ' + str(OUT)}")


if __name__ == "__main__":
    main()
