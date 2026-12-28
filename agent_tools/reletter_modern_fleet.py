"""Restore clipped hull codes on the Modern fleet combat silhouettes.

Hulls stay as they are in gfx/. Only the letters are cleared and stamped again,
plus the carrier tier marks, so rerunning gives the same result.
Default: write previews. --install copies them into gfx/ if the sources in
gfx/ have not changed since the preview.
"""
import argparse
import hashlib
import io
import json
import shutil
import subprocess

from PIL import Image, ImageDraw

from generate_naval_class_icons import LARGE, MOD, OUT, clear, save

LETTER_COMMIT = "75ad73736"  # last commit with the unclipped FF and DD silhouettes
STAGE = OUT / "modern_letters"
TIERS = ("", "_I", "_II", "_III", "_IV")
# class: [(clear box, letter crop box, paste position)] for each frame
AREAS = {
    "destroyer": [((26, 0, 43, 9), (26, 1, 38, 10), (26, 0)),
                  ((43, 0, 60, 9), (45, 1, 57, 10), (45, 0))],
    "light_cruiser": [((40, 0, 56, 8), (40, 2, 53, 10), (40, 0)),
                      ((56, 0, 72, 8), (59, 2, 72, 10), (59, 0))],
    "carrier": [((64, 0, 80, 9), (64, 0, 77, 9), (64, 0)),
                ((80, 0, 96, 9), (83, 0, 96, 9), (83, 0))],
    "submarine": [((33, 0, 48, 8), (51, 1, 63, 9), (20, 1)),
                  ((48, 0, 63, 8), (51, 1, 63, 9), (64, 1))],
}


def committed(rel):
    data = subprocess.check_output(["git", "show", f"{LETTER_COMMIT}:{rel}"], cwd=MOD)
    return Image.open(io.BytesIO(data)).convert("RGBA")


def build(name, tier, letters):
    im = Image.open(MOD / (LARGE % (name + tier))).convert("RGBA")
    for box, _, _ in AREAS[name]:
        clear(im, box)
    if name == "submarine":
        # The old letters hid the top outline of the conning tower.
        for i, alpha in enumerate((90, 224, 240, 240, 200, 60)):
            im.putpixel((33 + i, 7), (235, 235, 235, alpha))
            im.putpixel((62 - i, 7), (235, 235, 235, alpha))
    for _, crop, pos in AREAS[name]:
        part = letters.crop(crop)
        clear(im, (*pos, pos[0] + part.width, 9 if name == "submarine" else pos[1] + part.height))
        im.alpha_composite(part, pos)
    if name == "carrier" and tier:
        # Restore the capital ship diamond and numeral that the hull redraw cut off.
        marked = committed(LARGE % (name + tier))
        for y in range(9):
            for x in (*range(20), *range(im.width - 20, im.width)):
                if marked.getpixel((x, y)) != letters.getpixel((x, y)):
                    im.putpixel((x, y), marked.getpixel((x, y)))
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--install", action="store_true")
    args = ap.parse_args()
    rels = [LARGE % (n + t) for n in AREAS for t in TIERS]
    digest = {r: hashlib.sha256((MOD / r).read_bytes()).hexdigest() for r in rels}
    record = STAGE / "sources.json"
    if args.install:
        if json.loads(record.read_text()) != digest:
            raise SystemExit("Nothing installed. gfx/ changed since the preview.")
        for r in rels:
            shutil.copyfile(STAGE / r, MOD / r)
        print(len(rels), "silhouettes installed")
        return
    zoom = 5
    sheet = Image.new("RGB", (1660, 8 * 112), (62, 74, 84))
    draw = ImageDraw.Draw(sheet)
    row = 0
    for name in AREAS:
        letters = committed(LARGE % name)
        for tier in TIERS:
            rel = LARGE % (name + tier)
            im = build(name, tier, letters)
            save(im, "../naval_class_icons/modern_letters/" + rel)
            if tier in ("", "_III"):
                old = Image.open(MOD / rel).convert("RGBA")
                for col, (label, pic) in enumerate((("BEFORE ", old), ("AFTER ", im))):
                    big = pic.resize((pic.width * zoom, pic.height * zoom), Image.NEAREST)
                    draw.text((col * 830 + 8, row * 112 + 2), label + name + tier, fill="white")
                    sheet.paste(big, (col * 830 + 8, row * 112 + 15), big)
                row += 1
    record.write_text(json.dumps(digest))
    sheet.save(OUT / "modern_letters.png")
    print(len(rels), "previews written")


if __name__ == "__main__":
    main()
