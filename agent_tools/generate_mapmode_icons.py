"""Render three mapmode treatments into agent_tools/output, without installing them."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SOURCE = Path.home() / "Documents/Modding/Hearts of Iron IV/Legacy of Kattail/Mapmodes"
OUT = Path(__file__).parent / "output/mapmode_icons"
# Median opaque colours sampled at rows 2, 6, 10 and 14 of the backup sheets.
RAMPS = [
    [(200,200,200), (151,142,132), (112,104,96), (71,65,60)],
    [(255,230,181), (241,205,161), (188,155,114), (130,107,78)],
]
# Luminance contrast, edge lighting, shadow opacity.
STYLES = {"A": (95, 38, .52), "B": (185, 55, .74), "C": (110, 179, .86)}
LABELS = {"cores": "Coring", "rads": "Radiation", "superregions": "Superregions"}


def render(icon, style, selected):
    contrast, bevel, shadow = STYLES[style]
    pixels = np.asarray(icon, dtype=float)
    alpha = pixels[..., 3] / 255
    light = pixels[..., :3] @ [.299, .587, .114]
    low, high = np.percentile(light[alpha > .5], [5, 95])
    detail = np.clip((light - (low + high) / 2) / max(high - low, 30), -.6, .6)
    # Light from upper left. Padding prevents opposite edges from wrapping.
    height = np.pad(alpha * (.8 + (.95 if style == 'C' else .4) * detail), 1)
    slope = (height[2:, 1:-1] - height[:-2, 1:-1]) * .66
    slope += (height[1:-1, 2:] - height[1:-1, :-2]) * .34
    rows = np.arange(18)
    base = np.stack([np.interp(rows, [2, 6, 10, 14], c)
                     for c in zip(*RAMPS[selected])], axis=-1)
    shade = detail * contrast + bevel * slope
    rgb = base[:, None, :] + shade[..., None] * ([1, .9, .74] if selected else 1)
    face = Image.fromarray(np.dstack((rgb, pixels[..., 3])).clip(0, 255).astype('uint8'))
    rim = np.asarray(icon.getchannel("A").filter(ImageFilter.MaxFilter(3)))
    backing = Image.new("RGBA", icon.size, (9, 8, 6))
    backing.putalpha(Image.fromarray((rim * shadow).astype("uint8")))
    result = Image.alpha_composite(backing, face)
    if selected:
        # The selection frame belongs to the texture, including its darker corners.
        draw = ImageDraw.Draw(result)
        w, h = result.size
        for y in range(h):
            t = y / (h - 1)
            gold = (255, round(230 - 12*t), round(181 - 9*t), 255)
            if y in (0, h - 1):
                draw.line((1, y, w - 2, y), fill=gold)
                gold = (167, 137, 102, 255) if not y else (158, 130, 97, 255)
            for x in (0, w - 1):
                draw.point((x, y), fill=gold)
    return result


def sheet(records, scale):
    large = scale == 8
    w, h = (174, 158) if large else (68, 32)
    left, top = 155, 94
    canvas = Image.new("RGB", (left + 7*w + 16, top + h*len(records) + 14), "#151b1e")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, text, size=15, color="#e5e9e9"):
        draw.text((x, y), text, font=ImageFont.truetype("segoeui.ttf", size),
                  fill=color, anchor="mm")

    label(78, 28, f"MAPMODES   /   {scale}x", 16, "#ebc68a")
    for j, title in enumerate(["A   Faithful", "B   High contrast", "C   Embossed"]):
        label(left + (2*j+2)*w, 28, title, 18 if large else 15)
    for j, title in enumerate(["Source"] + ["Inactive", "Selected"] * 3):
        label(left + j*w + w//2, 66, title, 14, "#ebc68a" if j and j%2 == 0 else "#b8c5ca")
    for i, (name, images) in enumerate(records):
        y = top + i*h
        label(76, y+h//2, LABELS.get(name, name.capitalize()), 17 if large else 15)
        for j, icon in enumerate(images):
            x = left + j*w
            draw.rectangle((x+2, y+1, x+w-3, y+h-2), fill="#323b3e")
            canvas.paste(icon.resize((20*scale, 18*scale), Image.Resampling.NEAREST),
                         (x+w//2-10*scale, y+h//2-9*scale),
                         icon.getchannel("A").resize((20*scale, 18*scale), Image.Resampling.NEAREST))
    canvas.save(OUT / f"mapmodes_{scale}x.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--preview", action="store_true", help="Preview only (default)")
    args = parser.parse_args()
    records = []
    for path in sorted(args.source.glob("*.png")):
        icon = Image.open(path).convert("RGBA")
        if icon.size != (20, 18) or icon.getchannel("A").getextrema()[1] < 128:
            raise ValueError(f"Expected visible 20x18 artwork in {path}")
        images = [icon]
        for style in STYLES:
            folder = OUT / style
            folder.mkdir(parents=True, exist_ok=True)
            for selected, state in enumerate(["deselected", "selected"]):
                result = render(icon, style, selected)
                result.save(folder / f"{path.stem.lower()}_{state}.dds")
                images.append(result)
        records.append((path.stem.lower(), images))
    if not records:
        raise ValueError(f"No PNGs in {args.source}")
    for scale in (1, 8):
        sheet(records, scale)


if __name__ == "__main__":
    main()
