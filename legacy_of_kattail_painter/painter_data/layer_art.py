"""Text and freehand layers of the Focus Icon Generator: installed fonts, sizes, drawing. No Tk."""
from __future__ import annotations

import functools
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont

FONT_KEY = r"Software\Microsoft\Windows NT\CurrentVersion\Fonts"
FONT_TYPES = (".ttf", ".otf", ".ttc")
DEFAULT_FONTS = ("Arial Bold", "Arial", "Segoe UI")
LINE_SPACING = 0.15             # extra gap between lines, share of the font size
MAX_FONT_PIXELS = 1200


# ---------------------------------------------------------------- fonts
@functools.lru_cache(maxsize=1)
def fonts() -> dict[str, tuple[str, int]]:
    """{font name: (file, face index)} of the fonts installed for the machine and the user."""
    try:
        import winreg
    except ImportError:
        return {}
    folder = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    found = {}
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            key = winreg.OpenKey(hive, FONT_KEY)
        except OSError:
            continue
        with key:
            for i in range(winreg.QueryInfoKey(key)[1]):
                label, file, _ = winreg.EnumValue(key, i)
                path = folder / str(file)               # an absolute path replaces the folder
                if path.suffix.lower() not in FONT_TYPES or not path.is_file():
                    continue
                names = label.rsplit(" (", 1)[0]
                faces = names.split(" & ") if path.suffix.lower() == ".ttc" else [names]
                for index, name in enumerate(faces):    # a collection lists its faces in order
                    found[name.strip()] = (str(path), index)
    return dict(sorted(found.items(), key=lambda item: item[0].casefold()))


def default_font() -> str:
    names = fonts()
    return next((n for n in DEFAULT_FONTS if n in names), next(iter(names), ""))


@functools.lru_cache(maxsize=32)
def _font(name: str, pixels: int):
    if name not in fonts():
        raise ValueError(f"The font '{name}' is not installed")
    path, index = fonts()[name]
    try:
        return ImageFont.truetype(path, pixels, index=index)
    except OSError as exc:
        raise ValueError(f"The font '{name}' cannot be read: {exc}") from exc


@functools.lru_cache(maxsize=256)
def _text_box(text: str, name: str, pixels: int, align: str) -> tuple[int, int, int, int]:
    """Box round the text drawn at (0, 0): full lines, plus any ink that sticks out."""
    font = _font(name, pixels)
    lines = text.split("\n")
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))
    left, top, right, bottom = draw.multiline_textbbox((0, 0), text, font=font, align=align,
                                                       spacing=pixels * LINE_SPACING)
    ascent, descent = font.getmetrics()
    # Pillow's own line step, so the box ends below the last line's descenders
    step = draw.textbbox((0, 0), "A", font=font, stroke_width=0)[3] + pixels * LINE_SPACING
    full = step * (len(lines) - 1) + ascent + descent
    return (math.floor(min(left, 0)), math.floor(min(top, 0)),
            max(math.ceil(right), 1), max(math.ceil(max(bottom, full)), 1))


# ---------------------------------------------------------------- freehand lines
def stroke_box(strokes) -> tuple[int, int, int, int]:
    """Whole-pixel box round every line, so adding one never resamples the others."""
    xs = [x + s * k["width"] / 2 for k in strokes for x, _ in k["points"] for s in (-1, 1)]
    ys = [y + s * k["width"] / 2 for k in strokes for _, y in k["points"] for s in (-1, 1)]
    if not xs:
        return 0, 0, 1, 1
    x0, y0 = math.floor(min(xs)), math.floor(min(ys))
    return x0, y0, max(math.ceil(max(xs)), x0 + 1), max(math.ceil(max(ys)), y0 + 1)


def distance(point, line: np.ndarray) -> float:
    """Distance from a point to a polyline (n x 2)."""
    p = np.asarray(point, float)
    if len(line) == 1:
        return float(np.hypot(*(p - line[0])))
    a, d = line[:-1], np.diff(line, axis=0)
    t = np.clip(((p - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
    return float(np.hypot(*(a + d * t[:, None] - p).T).min())


# ---------------------------------------------------------------- layers
def is_empty(layer) -> bool:
    return layer.kind == "text" and not layer.text.strip() or layer.kind == "draw" and not layer.strokes


REFERENCE = 200                 # font pixels used to measure text


def native_size(layer) -> tuple[float, float]:
    """(width, height) at scale 1, in icon pixels."""
    if layer.kind == "draw":
        x0, y0, x1, y1 = stroke_box(layer.strokes)
        return x1 - x0, y1 - y0
    if is_empty(layer):
        return 1, 1
    x0, y0, x1, y1 = _text_box(layer.text, layer.font, REFERENCE, layer.align)
    k = max(layer.font_size, 0.5) / REFERENCE
    return (x1 - x0) * k, (y1 - y0) * k


def _shrunk(image: Image.Image, size) -> np.ndarray:
    return np.asarray(image.resize(size, Image.LANCZOS if min(size) > 1 else Image.BOX)).astype(np.float32) / 255


def render(layer, size: tuple[int, int], detail: int) -> np.ndarray:
    """Straight RGBA of `size` (width, height), drawn `detail` times larger and shrunk."""
    if layer.kind == "text":
        zoom = layer.scale * max(layer.stretch_x, layer.stretch_y)
        pixels = min(MAX_FONT_PIXELS, max(8, round(layer.font_size * zoom * detail)))
        x0, y0, x1, y1 = _text_box(layer.text, layer.font, pixels, layer.align)
        ink = Image.new("L", (x1 - x0, y1 - y0))
        ImageDraw.Draw(ink).multiline_text((-x0, -y0), layer.text, fill=255, font=_font(layer.font, pixels),
                                           align=layer.align, spacing=pixels * LINE_SPACING)
        alpha = _shrunk(ink, size)
        rgb = np.array(ImageColor.getrgb(layer.color)[:3], np.float32) / 255
        return np.dstack([np.broadcast_to(rgb, alpha.shape + (3,)), alpha]).astype(np.float32)
    x0, y0, x1, y1 = stroke_box(layer.strokes)
    k = max(size[0] / (x1 - x0), size[1] / (y1 - y0)) * detail
    k = min(k, 4096 / max(x1 - x0, y1 - y0))
    big = (max(1, round((x1 - x0) * k)), max(1, round((y1 - y0) * k)))
    out = np.zeros((size[1], size[0], 4), np.float32)          # premultiplied
    for stroke in layer.strokes:
        ink = Image.new("L", big)
        draw = ImageDraw.Draw(ink)
        r = max(stroke["width"] * k / 2, 0.5)
        pts = [((x - x0) * k, (y - y0) * k) for x, y in stroke["points"]]
        if len(pts) > 1:
            draw.line(pts, fill=255, width=max(1, round(2 * r)))
        for x, y in pts:                                        # round joints and ends
            draw.ellipse((x - r, y - r, x + r, y + r), fill=255)
        alpha = _shrunk(ink, size)[..., None]
        rgb = np.array(ImageColor.getrgb(stroke["color"])[:3], np.float32) / 255
        out = np.concatenate([rgb * alpha, alpha], 2) + out * (1 - alpha)
    a = out[..., 3:]
    return np.concatenate([np.where(a > 1e-4, out[..., :3] / np.maximum(a, 1e-4), 0), a], 2).astype(np.float32)
