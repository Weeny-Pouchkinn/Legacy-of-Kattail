"""Writes the textures of the Wonders panel to gfx/interface/wonders/panel/.

    python agent_tools/wonder_assets.py

Icons come from wonder_icons.py and crossing_icons.py (drawn by code), the list
of Wonders from wonder_data.py.
"""
from PIL import Image, ImageDraw

import crossing_icons as c
import wonder_data
import wonder_icons as w

OUT = w.ROOT / "gfx/interface/wonders/panel"
OLC = w.ROOT / "gfx/interface/olc"
SIZE = 48
WONDERS = {**{n: w.WONDERS[n] for n in wonder_data.WONDERS}, **{n: row[1] for n, row in wonder_data.CROSSINGS.items()}}
LANDMARKS = wonder_data.LANDMARKS


def save(im, name):
    im.save(OUT / f"lok_wonder_{name}.png")


def big(im):
    return im.resize((SIZE, SIZE), Image.LANCZOS)


def strip(frames):
    im = Image.new("RGBA", (sum(f.width for f in frames), frames[0].height))
    for i, f in enumerate(frames):
        im.paste(f, (i * f.width, 0))
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    provinces, states = c.load_map()
    for n, source in WONDERS.items():
        if callable(source):
            mask = w.flatten(source())
            built, ruined, grey = w.paint(mask), w.paint(w.ruin(mask, n)), c.grey(mask)
        else:
            built, ruined, grey = c.draw(provinces, states, *c.CROSSINGS[source][:4])
        save(big(built), f"{n}")
        if callable(source):
            save(big(ruined), f"{n}_ruined")
        elif len(wonder_data.CROSSINGS[n]) > 3:
            save(big(grey), f"{n}_grey")
        if n in LANDMARKS:
            save(strip([built, ruined]), f"{n}_landmark")
    bar = Image.open(OLC / "lok_olc_share_bar.png").convert("RGBA")
    save(bar, "share_bar")

    # The empty face of the space button, with the tower on it.
    face = Image.open(OLC / "buttons/lok_olc_btn_toggle.png").convert("RGBA")
    line = face.crop((6, 0, 7, face.height))
    for x in range(6, face.width - 6):
        face.paste(line, (x, 0))
    tower = w.paint(w.flatten(w.lutecie_tower()))
    face.alpha_composite(tower, ((face.width - tower.width) // 2, (face.height - tower.height) // 2))
    save(face, "btn_toggle")
    # Pause button: the empty face of the upgrade button with two bars.
    face = Image.open(OLC / "buttons/lok_olc_btn_launch.png").convert("RGBA")
    line = face.crop((5, 0, 6, face.height))
    for x in range(5, face.width - 5):
        face.paste(line, (x, 0))
    d = ImageDraw.Draw(face)
    for x in (10, 18):
        d.rectangle((x, 9, x + 4, 22), fill=(214, 196, 160, 255), outline=(92, 80, 60, 255))
    save(face, "btn_pause")
    print(f"{len(list(OUT.glob('*.png')))} textures in {OUT.relative_to(w.ROOT)}")


if __name__ == "__main__":
    main()
