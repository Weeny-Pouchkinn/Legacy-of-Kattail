"""Preview fixed-wing liveries and generate equipment DDS without installing them."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import aircraft_paint as A
import install_aircraft as I

NAMES = ("f16", "f15c", "a10", "viking", "b1", "b52", "zvezda", "c17", "mig31", "f111")
OUT = A.OUTPUT / "palettes"


def keys(palette, nuclear):
    if nuclear:
        return ("nuclear",) * 2 if palette == "light_grey" else (palette + "_marked",) * 2
    return ("normal", "light") if palette == "light_grey" else (palette, palette)


def preview(palette):
    jobs = {(name, keys(palette, key == "nuclear")[1], tier)
            for name, key, tier in (I.ICON | I.LIST_ICON).values() if name in NAMES}
    folder = OUT / palette
    folder.mkdir(parents=True, exist_ok=True)
    I.write_icons(jobs, folder)
    page = Image.new("RGB", (1480, 90 + 386 * (len(NAMES) + len(I.NUCLEAR))), "#20272b")
    draw = ImageDraw.Draw(page)

    def label(x, y, text, size, colour="white"):
        draw.text((x, y), text, font=ImageFont.truetype("arialbd.ttf", size), fill=colour)

    label(22, 12, "LIGHT GREY   /   DEFAULT" if palette == "light_grey" else palette.upper() + "   /   CAMOUFLAGE", 30)
    for i, title in enumerate(("UPPER SURFACES", "UNDERSIDE", "PROFILE")):
        label(22 + i * 480, 60, title, 16, "#bdc9cb")
    row = 0
    for name in NAMES:
        for nuclear in (False, True):
            if nuclear and name not in I.NUCLEAR:
                continue
            model, icon = keys(palette, nuclear)
            y = 90 + row * 386
            row += 1
            for col, view in enumerate(("view", "below", "icon")):
                art = Image.open(A.V.CACHE / f"{name}_{model}_{view}.png").convert("RGBA")
                if col == 0:
                    draw.rectangle((20, y, 1459, y + 319), fill=art.getpixel((0, 0))[:3])
                if col == 2:
                    art.thumbnail((457, 320), Image.LANCZOS)
                page.paste(art, (20 + 480 * col + (480 - art.width) // 2, y), art)
            label(22, y + 338, A.AIRCRAFT[name]["label"].upper(), 19)
            label(510, y + 339, "NUCLEAR" if nuclear else "CONVENTIONAL", 17, "#eac572" if nuclear else "#bdc9cb")
            tiers = sorted((t for n, k, t in jobs if (n, k) == (name, icon)), key=lambda t: t or 0)
            for j, tier in enumerate(tiers):
                art = Image.open(folder / Path(I.icon_name(name, icon, tier)).name).convert("RGBA")
                page.paste(art, (710 + j * 187, y + 352 - art.height // 2), art)
    page.save(OUT / f"{palette}_aircraft.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet-only", action="store_true")
    parser.add_argument("--palette", choices=list(A.PALETTES))
    parser.add_argument("--only", nargs="+", choices=NAMES, default=NAMES, help="paint and render only these, the sheet still shows all")
    args = parser.parse_args()
    for palette in ([args.palette] if args.palette else A.PALETTES):
        if not args.sheet_only and palette != "light_grey":
            base = A.PALETTES[palette]
            trim = "nose" if base.get("full_blue") else "belly"
            marked = dict(base, marked=True)
            if not base.get("land_pattern"):
                marked[trim] = A.LIVERIES["nuclear"]["belly"]
            for name in args.only:
                paints = {palette: base}
                if name in I.NUCLEAR:
                    paints[palette + "_marked"] = marked
                A.paint(name, paints)
            A.render([n for n in args.only if n in I.NUCLEAR], [palette, palette + "_marked"])
            A.render([n for n in args.only if n not in I.NUCLEAR], [palette])
        preview(palette)
