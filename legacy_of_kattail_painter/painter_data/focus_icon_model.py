"""Focus Icon Generator model: layer stack, territory masks, fitting, rendering,
flag templates, focus-icon output (.tga + .gfx sprites) and saved setups. No Tk.

An icon is a background plus an ordered list of layers (bottom to top):
  image  - an imported picture
  flag   - a country flag drawn through a flag template
  shape  - a country shape (territory) shaded and filled with a colour or flag
  text   - typed text in an installed font (layer_art.py)
  draw   - freehand lines (layer_art.py)
Flag and shape layers are fixed (their own tag / picked states) or dynamic
(filled in with the tag being generated). Any dynamic layer makes the
composition a batch: one icon per tag, with at most one dynamic layer per kind.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import re
import shutil
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import layer_art
from model import parse, child, scalar, value

HERE = Path(__file__).resolve().parent
ASSET_DIR = HERE / "focus_icon_assets"
TEMPLATE_DIR = HERE / "flag_templates"
SETUP_DIR = HERE / "focus_icon_setups"
SHAPE_DUMP_DIR = HERE / "generated_shapes"
OUTSIDE_DIR = HERE / "generated_icons"
SAVED_SHAPE_DIR = HERE / "saved_shapes"
LIBRARY_DIR = HERE / "focus_icon_library"
# Libraries are the sub-folders of LIBRARY_DIR (see library_kinds); these always exist.
LIBRARY_KINDS = ("backgrounds", "idea_backgrounds", "decision_backgrounds", "decision_category_backgrounds",
                 "portrait_backgrounds", "tech_backgrounds", "images")
PORTRAIT_CREDIT = "Elowiny Kitbash"     # default image credit of portraits made here
IMAGE_TYPES = (".png", ".dds", ".tga", ".jpg", ".jpeg", ".bmp", ".pdn")
BATCH_TAG = "@batch"            # flag fill that follows the tag being generated
GOALS_DIR = "gfx/interface/goals"
DEFAULT_FOLDER = "country_targets"
OUTPUT_DIR = f"{GOALS_DIR}/{DEFAULT_FOLDER}"     # default output folder
from file_layout import SPRITES
GFX_FILE = SPRITES["focus"]


@dataclass(frozen=True)
class IconType:
    """What an icon is made for: canvas size, where it is written and how it is named."""
    label: str
    size: tuple                  # (width, height)
    root: str                    # folder the output folder is chosen in
    gfx: str                     # sprite file
    prefix: str                  # sprite name = prefix + file name (what the game looks up)
    shine: bool                  # write a _shine sprite too (focuses)
    pool: str                    # background library
    default_folder: str          # "" = the root itself
    background: str = ""         # default background (an ASSET_DIR file name; "" = empty)
    batch: bool = True           # dynamic layers allowed (one icon per tag)
    suffix: str = ""             # sprite name = prefix + file name + suffix


ICON_TYPES = {
    "focus": IconType("Focus", (100, 88), "gfx/interface/goals", GFX_FILE, "", True, "backgrounds", "country_targets",
                      "BACKGROUND.png"),
    "idea": IconType("National spirit", (60, 68), "gfx/interface/ideas", SPRITES["idea"], "GFX_idea_",
                     False, "idea_backgrounds", ""),
    "decision": IconType("Decision", (33, 32), "gfx/interface/decisions", SPRITES["decision"],
                         "GFX_decision_", False, "decision_backgrounds", ""),
    "decision_category": IconType("Decision category", (52, 40), "gfx/interface/decisions",
                                  SPRITES["decision_category"], "GFX_decision_category_", False,
                                  "decision_category_backgrounds", ""),
    # Portraits become a portrait pair (large + generated small) through the character
    # store, not plain sprites: root, gfx and prefix only describe where they end up.
    "portrait": IconType("Portrait", (156, 210), "gfx/leaders/large_portraits", SPRITES["portrait"],
                         "GFX_portrait_", False, "portrait_backgrounds", "", "PORTRAIT BACKGROUND.png", False),
    # The game finds a technology's icon by name: GFX_<technology>_medium. Naming the icon
    # after an existing technology is how it is applied to it (there is no picture key).
    "tech": IconType("Technology", (64, 64), "gfx/interface/technologies", SPRITES["tech"],
                     "GFX_", False, "tech_backgrounds", "", "", False, "_medium"),
}


def icon_type(kind: str) -> IconType:
    if kind not in ICON_TYPES:
        raise ValueError(f"Unknown icon type {kind!r}")
    return ICON_TYPES[kind]
SETUP_VERSION = 1

SS = 4                          # supersampling factor
SPACE_CONTINENTS = {"muno", "xenon", "offmap"}
SPACE_CONTINENT_PREFIXES = ("jublio",)
ELONGATED_SPAN = 0.5            # a country spanning this share of the map width is "elongated"

# shape fitting
ANGLE_STEP = 2
ANGLE_PENALTY = 0.01
OUTSIDE_TOLERANCE = 0.01

# shape shading
GRADIENT_TOP, GRADIENT_BOTTOM = 0.72, 0.22
BEVEL_STRENGTH = 0.30
TINT_SATURATION = 0.55
COLOR_LIGHTNESS = 0.45
OUTLINE_RGB = (22, 14, 12)
SHADOW_OPACITY = 0.55
EDGE_SMOOTHING = 0.6
SHAPE_DUMP_SIZE = 128
SHAPE_DUMP_MARGIN = 11
NAME_PATTERN = re.compile(r"[A-Za-z0-9_]+")


# ================================================================ data classes
@dataclass
class Layer:
    kind: str                       # image | flag | shape | text | draw
    name: str = ""
    visible: bool = True
    dynamic: bool = False
    x: float = 0.0                  # shape: fit-circle centre; others: top-left of the unrotated box
    y: float = 0.0
    scale: float = 1.0
    stretch_x: float = 1.0          # width / height factors on top of scale (shapes: of the radius)
    stretch_y: float = 1.0
    skew: float = 0.0               # sideways slant: x moves by skew * y before turning
    mirror: bool = False
    angle: float = 0.0              # all but shapes: counter-clockwise degrees about the centre
    opacity: float = 1.0
    outline: bool = True            # dark edge + drop shadow (all layer kinds)
    outline_width: float = 0.5      # icon pixels
    outline_strength: float = 0.5   # scales the edge and its shadow (0..2)
    shadow: bool = False            # cast shadow under the layer (and its outline)
    shadow_x: float = 2.0           # offset in icon pixels (right / down)
    shadow_y: float = 2.0
    shadow_blur: float = 1.5        # softness in icon pixels
    shadow_opacity: float = 0.6
    shadow_color: str = "#000000"
    hue: float = 0.0                # hue shift in degrees (-180..180), all layer kinds
    tint_color: str = "#c08040"
    tint_strength: float = 0.0      # 0 = no tint, 1 = fully recoloured
    image: str = ""                 # image layers
    tag: str = ""                   # fixed flag/shape layers
    ideology: str = "ruling"        # flag layers and flag fills: "ruling" or an ideology
    template: str = "Flag Waving"   # flag layers
    mirror_artwork: bool = False
    states: list = field(default_factory=list)   # fixed shape layers: picked state ids
    fill: str = "country"           # shape layers: country | custom | flag
    fill_tag: str = ""              # flag fill source: "" = the shape's own country, BATCH_TAG, or a tag
    color: str = "#808080"          # custom fill; text colour; pen colour for new lines
    text: str = ""                  # text layers
    font: str = ""                  # installed font name (layer_art.fonts)
    font_size: float = 24.0         # icon pixels at scale 1
    align: str = "center"           # left | center | right
    line_width: float = 3.0         # draw layers: pen width for new lines
    strokes: list = field(default_factory=list)  # draw layers: {"points", "width", "color"}, own coordinates
    radius: float = 28.0            # fit circle radius
    flow_out: float = 0.2
    auto_fit: bool = True
    rotation: float = 0.0
    max_rotation: int = 30
    grime: bool = True
    grime_opacity: float = 0.55
    mask: str = ""                  # base64 PNG (mode L); white = hidden. Fixed: icon size x SS.
                                    # Relative: the layer's box plus MASK_MARGIN on each side.
    mask_relative: bool = True      # mask moves, resizes, turns and mirrors with the layer
    mask_outline: bool = False      # outline the cut edge (False: clean cut, outline hidden too)
    mask_soft: bool = True          # anti-aliased cut (False: sharp pixel edge)
    shading: bool = True
    shading_strength: float = 1.0

    def label(self) -> str:
        if self.kind == "image":
            return self.name or Path(self.image).name or "Image"
        if self.kind == "text":
            return self.name or "Text: " + (" ".join(self.text.split())[:30] or "(empty)")
        if self.kind == "draw":
            n = len(self.strokes)
            return f"{self.name or 'Drawing'} ({n} line{'' if n == 1 else 's'})"
        what = "dynamic" if self.dynamic else (self.tag or (f"{len(self.states)} states" if self.states else "unset"))
        if self.kind == "shape" and self.fill == "flag" and self.fill_tag:
            what += ", flag of " + ("batch tag" if self.fill_tag == BATCH_TAG else self.fill_tag)
        kind = "Flag" if self.kind == "flag" else "Country shape"
        return f"{self.name or kind} ({what})"


@dataclass
class Composition:
    background: str = ""
    layers: list = field(default_factory=list)
    grime_texture: str = ""
    shading_texture: str = ""
    exclude_space: bool = True
    exclude_elongated: bool = True
    land_only: bool = False
    exclude: list = field(default_factory=list)
    include: list = field(default_factory=list)     # if set, only these tags (filters skipped)
    output_folder: str = DEFAULT_FOLDER              # folder inside the icon type's root ("" = root)
    icon_type: str = "focus"                         # focus | idea | decision | decision_category

    def dynamic_layers(self, kind=None):
        return [l for l in self.layers if l.dynamic and l.kind in ("flag", "shape") and (kind is None or l.kind == kind)]

    @property
    def is_batch(self) -> bool:
        return bool(self.dynamic_layers()) or any(
            l.kind == "shape" and l.fill == "flag" and l.fill_tag == BATCH_TAG for l in self.layers)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["version"] = SETUP_VERSION
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Composition":
        layers = [layer_from_dict(l) for l in data.get("layers", [])]
        top = {f.name for f in fields(cls)} - {"layers"}
        return cls(layers=layers, **{k: v for k, v in data.items() if k in top})


def layer_from_dict(data: dict) -> Layer:
    """A layer from saved data; unknown fields are ignored. Masks saved before relative
    masks existed were fixed to the background, so they stay fixed."""
    known = {f.name for f in fields(Layer)}
    values = {k: v for k, v in data.items() if k in known}
    if values.get("mask") and "mask_relative" not in data:
        values["mask_relative"] = False
    return Layer(**values)


def default_background(kind: str) -> str:
    name = icon_type(kind).background
    return str(ASSET_DIR / name) if name and (ASSET_DIR / name).is_file() else ""


def default_composition(kind: str = "focus") -> Composition:
    """Focus: the invade_1 look (medallion background, one dynamic country shape).
    Portrait: the default portrait background and no layers (no batches).
    Other types: an empty background and one dynamic country shape."""
    spec = icon_type(kind)
    comp = Composition(background=default_background(kind),
                       grime_texture=str(ASSET_DIR / "GRIME MASK.png"),
                       shading_texture=str(ASSET_DIR / "TOP LAYER SHADING.png"),
                       icon_type=kind, output_folder=spec.default_folder)
    if not spec.batch:
        return comp
    shape = Layer("shape", dynamic=True)
    w, h = spec.size
    if comp.background:
        shape.x, shape.y, shape.radius = medallion_circle(load_rgba(comp.background))
    else:
        shape.x, shape.y, shape.radius = w / 2, h / 2, min(w, h) * 0.38
    comp.layers.append(shape)
    return comp


def convert_type(comp: Composition, kind: str) -> None:
    """Switch icon type: layers are scaled to the new canvas; a background that does not fit
    the new size becomes the type's default (or Empty); the output folder becomes the
    type's default. A type without batches makes every layer fixed."""
    old, new = icon_type(comp.icon_type).size, icon_type(kind).size
    sx, sy = new[0] / old[0], new[1] / old[1]
    s = min(sx, sy)
    for l in comp.layers:
        if l.kind == "shape":
            l.x, l.y, l.radius = round(l.x * sx, 1), round(l.y * sy, 1), round(l.radius * s, 1)
        else:
            l.x, l.y, l.scale = round(l.x * sx, 1), round(l.y * sy, 1), round(l.scale * s, 3)
        l.outline_width = max(0.25, round(l.outline_width * max(s, 0.5) * 4) / 4)
        l.shadow_x, l.shadow_y = round(l.shadow_x * s, 2), round(l.shadow_y * s, 2)
        l.shadow_blur = round(l.shadow_blur * s, 2)
        if not icon_type(kind).batch:
            l.dynamic = False
            if l.fill_tag == BATCH_TAG:
                l.fill_tag = ""
    try:
        fits = bool(comp.background) and open_image(comp.background).size == new
    except (OSError, ValueError):
        fits = False
    if not fits:
        comp.background = default_background(kind)
    comp.icon_type = kind
    comp.output_folder = icon_type(kind).default_folder


def fit_inside(size: tuple[int, int], canvas: tuple[int, int], centre=None) -> tuple[float, float, float]:
    """(scale, x, y) for a w x h picture: shrunk (never enlarged) to fit inside the canvas
    (width, height) and centred on `centre` (default: the canvas centre)."""
    w, h = max(size[0], 1), max(size[1], 1)
    scale = min(1.0, canvas[0] / w, canvas[1] / h)
    scale = np.floor(scale * 1000) / 1000 if scale < 1 else 1.0
    cx, cy = centre if centre is not None else (canvas[0] / 2, canvas[1] / 2)
    return float(scale), round(cx - w * scale / 2, 1), round(cy - h * scale / 2, 1)


def problems(comp: Composition) -> list[str]:
    out = []
    if comp.icon_type not in ICON_TYPES:
        out.append(f"Unknown icon type {comp.icon_type!r}.")
    if comp.background and not Path(comp.background).is_file():
        out.append("The background file is missing.")
    if comp.icon_type in ICON_TYPES and not icon_type(comp.icon_type).batch and comp.is_batch:
        out.append(f"{icon_type(comp.icon_type).label}s are made one at a time: untick Dynamic on every layer "
                   "and take flag fills from a chosen country.")
    if len(comp.dynamic_layers("flag")) > 1:
        out.append("A batch can have only one dynamic flag layer.")
    if len(comp.dynamic_layers("shape")) > 1:
        out.append("A batch can have only one dynamic country shape layer.")
    for i, l in enumerate(comp.layers, 1):
        if l.kind == "image" and not Path(l.image).is_file():
            out.append(f"Layer {i}: image file missing.")
        if l.kind == "text" and l.font not in layer_art.fonts():
            out.append(f"Layer {i}: the font '{l.font}' is not installed." if l.font else f"Layer {i}: choose a font.")
        if l.kind == "flag" and not l.dynamic and not l.tag:
            out.append(f"Layer {i}: choose the flag's country.")
        if l.kind == "flag" and not (TEMPLATE_DIR / l.template / "template.json").is_file():
            out.append(f"Layer {i}: flag template '{l.template}' missing.")
        if l.kind == "shape" and not l.dynamic and not l.tag and not l.states:
            out.append(f"Layer {i}: choose a country or pick states.")
    return out


# ================================================================ imaging helpers
def open_image(path) -> Image.Image:
    """Open any supported picture as RGBA; a Paint.NET .pdn gives its flattened image
    (the full-size composite thumbnail Paint.NET stores in the file header)."""
    path = Path(path)
    if path.suffix.lower() == ".pdn":
        blob = path.read_bytes()
        if blob[:4] != b"PDN3":
            raise ValueError(f"{path.name} is not a Paint.NET file")
        size = blob[4] | (blob[5] << 8) | (blob[6] << 16)
        header = blob[7:7 + size].decode("utf-8", "replace")
        dims = re.search(r'width="(\d+)" height="(\d+)"', header)
        thumb = re.search(r'png="([^"]+)"', header)
        if not thumb:
            raise ValueError(f"{path.name} has no stored image")
        img = Image.open(io.BytesIO(base64.b64decode(thumb.group(1)))).convert("RGBA")
        if dims and img.size != tuple(map(int, dims.groups())):
            raise ValueError(f"{path.name}: Paint.NET stored only a reduced preview; flatten it to PNG first")
        return img
    with Image.open(path) as im:
        return im.convert("RGBA")


def load_rgba(path) -> np.ndarray:
    return np.asarray(open_image(path)).astype(np.float32) / 255.0


def to_image(rgba: np.ndarray) -> Image.Image:
    return Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def resize_f(arr: np.ndarray, size: tuple[int, int], resample=Image.LANCZOS) -> np.ndarray:
    """Resize a 2-D float array to (width, height)."""
    return np.asarray(Image.fromarray(arr.astype(np.float32), "F").resize(size, resample)).clip(0, 1)


def resize_rgba(arr: np.ndarray, size: tuple[int, int], resample=Image.BICUBIC) -> np.ndarray:
    return np.dstack([resize_f(arr[..., c], size, resample) for c in range(arr.shape[2])])


def blur(arr: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian blur with edge padding. Wide blurs of big arrays run at half resolution
    (about 5x faster; mean difference ~0.02%, at most ~2% right at hard edges)."""
    if sigma <= 0:
        return arr
    h, w = arr.shape
    if sigma >= 2 and min(h, w) >= 16:
        p = np.pad(arr.astype(np.float32), ((0, h % 2), (0, w % 2)), mode="edge")
        half = p.reshape(p.shape[0] // 2, 2, p.shape[1] // 2, 2).mean((1, 3))
        half = _blur_exact(half, np.sqrt(sigma * sigma - 1) / 2)      # the 2x2 average already blurs a little
        up = Image.fromarray(half.astype(np.float32), "F").resize((p.shape[1], p.shape[0]), Image.BILINEAR)
        return np.asarray(up)[:h, :w]
    return _blur_exact(arr, sigma)


def _blur_exact(arr: np.ndarray, sigma: float) -> np.ndarray:
    """Separable gaussian blur with edge padding (numpy only)."""
    if sigma <= 0:
        return arr
    r = max(1, int(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    out = arr.astype(np.float32)
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (r, r)
        p = np.pad(out, pad, mode="edge")
        acc = np.zeros_like(out)
        n = out.shape[axis]
        for i, w in enumerate(k):
            acc += w * (p[i:i + n] if axis == 0 else p[:, i:i + n])
        out = acc
    return out


def max_filter(arr: np.ndarray, size: int) -> np.ndarray:
    return np.asarray(Image.fromarray(arr.astype(np.float32), "F").filter(ImageFilter.MaxFilter(size)))


def shift(arr: np.ndarray, dy: int, dx: int) -> np.ndarray:
    out = np.zeros_like(arr)
    h, w = arr.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = arr[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return out


def crop_to_content(arr: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    ys, xs = np.where(arr > threshold)
    if not len(xs):
        return arr
    return arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def rotated(mask: np.ndarray, angle: float) -> np.ndarray:
    """Rotate counter-clockwise by `angle` degrees and crop."""
    im = Image.fromarray(mask.astype(np.float32), "F").rotate(angle, Image.BILINEAR, expand=True)
    return crop_to_content(np.asarray(im))


def overlay_blend(base: np.ndarray, blend: np.ndarray) -> np.ndarray:
    return np.where(base < 0.5, 2 * base * blend, 1 - 2 * (1 - base) * (1 - blend))


def luminance(rgb: np.ndarray) -> np.ndarray:
    return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


def over(dst: np.ndarray, src: np.ndarray, x: int = 0, y: int = 0, opacity: float = 1.0) -> None:
    """Alpha-composite straight-alpha `src` onto `dst` (in place) at (x, y)."""
    h, w = dst.shape[:2]
    sh, sw = src.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + sw, w), min(y + sh, h)
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    sa = s[..., 3:4] * opacity
    da = d[..., 3:4]
    oa = sa + da * (1 - sa)
    rgb = np.where(oa > 0, (s[..., :3] * sa + d[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6), 0)
    dst[y0:y1, x0:x1] = np.concatenate([rgb, oa], axis=2)


def downsample(premult_rgb: np.ndarray, alpha: np.ndarray, factor: int = SS) -> np.ndarray:
    """Box-filter a supersampled premultiplied layer to straight RGBA."""
    h, w = alpha.shape[0] // factor, alpha.shape[1] // factor
    rgb = premult_rgb[:h * factor, :w * factor].reshape(h, factor, w, factor, 3).mean((1, 3))
    a = alpha[:h * factor, :w * factor].reshape(h, factor, w, factor).mean((1, 3))
    rgb = np.where(a[..., None] > 0, rgb / np.maximum(a[..., None], 1e-6), 0)
    return np.dstack([rgb, a]).astype(np.float32)


OUTLINE_PAD = 3


def rotate_rgba(rgba: np.ndarray, angle: float) -> np.ndarray:
    """Rotate counter-clockwise about the centre (canvas grows), premultiplied."""
    if not angle % 360:
        return rgba
    a = rgba[..., 3]

    def rot(channel):
        return np.asarray(Image.fromarray(channel.astype(np.float32), "F").rotate(angle, Image.BICUBIC, expand=True))
    ra = np.clip(rot(a), 0, 1)
    rgb = np.dstack([rot(rgba[..., c] * a) for c in range(3)])
    rgb = np.where(ra[..., None] > 1e-4, rgb / np.maximum(ra[..., None], 1e-4), 0)
    return np.dstack([np.clip(rgb, 0, 1), ra]).astype(np.float32)


def skewed(arr: np.ndarray, skew: float) -> np.ndarray:
    """Slant a 2-D array sideways about its centre (x moves by skew * y; the canvas widens)."""
    if not skew:
        return arr
    h, w = arr.shape
    pad = int(np.ceil(abs(skew) * h / 2))
    out = Image.fromarray(arr.astype(np.float32), "F").transform(
        (w + 2 * pad, h), Image.AFFINE, (1, -skew, skew * h / 2 - pad, 0, 1, 0), resample=Image.BICUBIC)
    return np.asarray(out).clip(0, 1)


def through_alpha(rgba: np.ndarray, change) -> np.ndarray:
    """Apply a 2-D resampling function to straight RGBA, premultiplied (no colour fringes)."""
    a = np.clip(change(rgba[..., 3]), 0, 1)
    rgb = np.dstack([change(rgba[..., c] * rgba[..., 3]) for c in range(3)])
    rgb = np.where(a[..., None] > 1e-4, rgb / np.maximum(a[..., None], 1e-4), 0)
    return np.dstack([np.clip(rgb, 0, 1), a]).astype(np.float32)


def _grow(arr: np.ndarray, axis: int) -> np.ndarray:
    """One-pixel max along an axis (in-place slices, no padding copies)."""
    out = arr.copy()
    if axis == 0:
        np.maximum(out[1:], arr[:-1], out=out[1:])
        np.maximum(out[:-1], arr[1:], out=out[:-1])
    else:
        np.maximum(out[:, 1:], arr[:, :-1], out=out[:, 1:])
        np.maximum(out[:, :-1], arr[:, 1:], out=out[:, :-1])
    return out


def dilate(alpha: np.ndarray, steps: int) -> np.ndarray:
    """Grow a mask by `steps` pixels with a near-round (octagonal) footprint:
    3x3 squares alternating with plus-shaped crosses."""
    out = alpha.astype(np.float32)
    for i in range(steps):
        if i % 2 == 0:
            out = _grow(_grow(out, 0), 1)
        else:
            out = np.maximum(_grow(out, 0), _grow(out, 1))
    return out


def edge_and_shadow(big_alpha: np.ndarray, width: float = 1.0, strength: float = 1.0):
    """Supersampled outline and drop-shadow alphas around a supersampled mask.
    width: outline thickness in icon pixels; strength: scales both (0 = none)."""
    if width <= 0 or strength <= 0:
        zero = np.zeros_like(big_alpha)
        return zero, zero
    edge = dilate(big_alpha, max(1, round(width * SS)))
    h, w = edge.shape
    if h % SS or w % SS:
        shadow = blur(shift(edge, SS, SS), SS)
    else:                       # a 1 px blur needs no supersampling: blur at icon size, repeat back
        small = edge.reshape(h // SS, SS, w // SS, SS).mean((1, 3))
        shadow = np.repeat(np.repeat(blur(shift(small, 1, 1), 1.0), SS, 0), SS, 1)
    return np.clip(edge * strength, 0, 1), np.clip(shadow * SHADOW_OPACITY * strength, 0, 1)


def outlined(rgba: np.ndarray, width: float = 1.0, strength: float = 1.0) -> np.ndarray:
    """The same dark edge and drop shadow the country shapes get, around any layer.
    The result is padded on every side; place it by its centre. The edge is traced
    supersampled; the layer's own pixels are composited over it unresampled."""
    p = OUTLINE_PAD + int(np.ceil(max(width, 0)))
    padded = np.pad(rgba, ((p, p), (p, p), (0, 0)))
    h, w = padded.shape[:2]
    big_a = resize_f(padded[..., 3], (w * SS, h * SS), Image.BICUBIC)
    edge, shadow = edge_and_shadow(big_a, width, strength)
    o_rgb = np.array(OUTLINE_RGB, np.float32) / 255
    out = downsample(o_rgb * edge[..., None], shadow * (1 - edge) + edge)
    over(out, padded)
    return out


def cast_shadow(alpha: np.ndarray, margin: int, layer: "Layer") -> np.ndarray:
    """The layer's cast shadow (straight RGBA) from its alpha on the icon plus `margin` pixels
    on every side (so parts just off the icon still cast); returned without the margin."""
    h, w = alpha.shape
    dx, dy = layer.shadow_x, layer.shadow_y
    moved = Image.fromarray(alpha.astype(np.float32), "F").transform(
        (w, h), Image.AFFINE, (1, 0, -dx, 0, 1, -dy), resample=Image.BILINEAR)
    a = np.clip(blur(np.asarray(moved), layer.shadow_blur) * layer.shadow_opacity, 0, 1)
    a = a[margin:h - margin, margin:w - margin]
    rgb = np.broadcast_to(np.array(hex_rgb(layer.shadow_color), np.float32) / 255, a.shape + (3,))
    return np.dstack([rgb, a]).astype(np.float32)


def shadow_margin(layer: "Layer") -> int:
    return int(np.ceil(abs(layer.shadow_x) + abs(layer.shadow_y) + 3 * layer.shadow_blur)) + 1


def hue_shift(rgb: np.ndarray, degrees: float) -> np.ndarray:
    """Rotate every pixel's hue (HSV), like an image editor's hue slider."""
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").convert("HSV")
    h, s, v = img.split()
    turn = round(degrees / 360 * 256) % 256
    h = h.point(lambda value: (value + turn) % 256)
    return np.asarray(Image.merge("HSV", (h, s, v)).convert("RGB")).astype(np.float32) / 255


def tinted(rgb: np.ndarray, color: str, strength: float) -> np.ndarray:
    """Recolour towards `color`, keeping each pixel's lightness (dark stays dark, light
    stays light), mixed in by `strength` (0..1)."""
    c = np.array(hex_rgb(color), np.float32) / 255
    lum = luminance(rgb)[..., None]
    colourised = np.where(lum < 0.5, c * 2 * lum, c + (1 - c) * (2 * lum - 1))
    return rgb * (1 - strength) + np.clip(colourised, 0, 1) * strength


def adjust_colour(rgb: np.ndarray, layer: "Layer") -> np.ndarray:
    """The layer's hue shift, then its tint (straight RGB, any shape (..., 3))."""
    if layer.hue % 360:
        rgb = hue_shift(rgb, layer.hue)
    if layer.tint_strength > 0:
        rgb = tinted(rgb, layer.tint_color, min(layer.tint_strength, 1.0))
    return rgb


def colour_adjusted(layer: "Layer") -> bool:
    return bool(layer.hue % 360) or layer.tint_strength > 0


def hex_rgb(color: str) -> tuple[int, int, int]:
    c = color.strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", c):
        raise ValueError(f"Use a #rrggbb colour, not {color!r}")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


# ================================================================ map data
class MapData:
    """Draft-aware access to territory, colours and flags through the painter's World."""

    def __init__(self, world):
        self.world = world
        world.load_map()
        self._states_cache = (None, None)
        self._triggers = {}
        names = re.findall(r"^\s*([a-z_]+)", world.docs.text("map/continent.txt").split("{", 1)[1], re.M)
        space = {str(i + 1) for i, n in enumerate(names) if n in SPACE_CONTINENTS or n.startswith(SPACE_CONTINENT_PREFIXES)}
        self.space_provinces = {pid for pid, r in world.provinces.items() if str(r.get("continent")) in space}
        self._lookup_size = int(world.map_ids.max()) + 1
        self._columns = None

    # -- script data
    def scripted_trigger_values(self, name: str, key: str) -> set[str]:
        cache_key = (name, key, self.world.docs.revision)
        if cache_key not in self._triggers:
            found = set()
            for path in sorted((self.world.root / "common/scripted_triggers").glob("*.txt")):
                text = self.world.docs.text(path.relative_to(self.world.root).as_posix())
                m = re.search(rf"(?m)^{name}\s*=\s*\{{", text)
                if not m:
                    continue
                depth, i = 1, m.end()
                while depth and i < len(text):
                    depth += {"{": 1, "}": -1}.get(text[i], 0)
                    i += 1
                found = set(re.findall(rf"\b{key}\s*=\s*(\w+)", re.sub(r"#[^\n]*", "", text[m.end():i])))
                break
            self._triggers[cache_key] = found
        return self._triggers[cache_key]

    def states(self) -> dict:
        revision = self.world.docs.revision
        if self._states_cache[0] != revision:
            offmap = {int(s) for s in self.scripted_trigger_values("is_offmap_state", "state") if s.isdigit()}
            out = {}
            for sid, state in self.world.states.items():
                if sid in offmap:
                    continue
                provinces = set(state.provinces) - self.space_provinces
                if provinces:
                    rel = self.world.state_relations(sid)
                    # cores added in dated history blocks count too (releasables use them)
                    text = re.sub(r"#[^\n]*", "", self.world.docs.text(state.path))
                    cores = rel["cores"] | set(re.findall(r"\badd_core_of\s*=\s*\"?(\w+)", text))
                    out[sid] = {"owner": rel["owner"], "cores": cores, "provinces": provinces}
            self._states_cache = (revision, out)
        return self._states_cache[1]

    def all_tags(self) -> list[str]:
        dynamic = set()
        for path in (self.world.root / "common/country_tags").glob("*.txt"):
            text = self.world.docs.text(path.relative_to(self.world.root).as_posix())
            if re.search(r"dynamic_tags\s*=\s*yes", text):
                dynamic |= set(re.findall(r'(?m)^\s*([A-Z0-9]{3})\s*=', text))
        return sorted(t for t in self.world.country_paths if t not in dynamic)

    def non_playable(self) -> set[str]:
        return self.scripted_trigger_values("is_non_playable_country", "tag") | \
            self.scripted_trigger_values("is_space_nation", "tag")

    # -- territory
    def territory(self, tag: str, cores_fallback: bool = True) -> tuple[set[int], str]:
        states = self.states().values()
        owned = set().union(*(s["provinces"] for s in states if s["owner"] == tag))
        if owned or not cores_fallback:
            return owned, "owned"
        return set().union(*(s["provinces"] for s in states if tag in s["cores"])), "cores"

    def state_territory(self, sids) -> set[int]:
        states = self.states()
        return set().union(*(states[s]["provinces"] for s in sids if s in states))

    def largest_owner(self, sids) -> str:
        states = self.states()
        picked = [states[s] for s in sids if s in states]
        return max(picked, key=lambda s: len(s["provinces"]))["owner"] if picked else ""

    def mask(self, provinces: set[int]) -> tuple[np.ndarray, float]:
        """Cropped territory mask and its span as a share of the map width."""
        lookup = np.zeros(self._lookup_size, bool)
        lookup[[p for p in provinces if p < self._lookup_size]] = True
        mask = lookup[self.world.map_ids]
        if not mask.any():
            raise ValueError("no territory")
        if mask[:, 0].any() and mask[:, -1].any():      # crosses the map seam
            empty = np.where(~mask.any(0))[0]
            if len(empty):
                mask = np.roll(mask, -int(empty[len(empty) // 2]), axis=1)
        ys, xs = np.where(mask)
        span = (xs.max() - xs.min() + 1) / mask.shape[1]
        return mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1], span

    def span(self, provinces: set[int]) -> float:
        """Share of the map width a province set covers (seam-aware), without a full mask."""
        if self._columns is None:      # first and last column of every province, computed once
            ids = self.world.map_ids
            h, w = ids.shape
            cols = np.broadcast_to(np.arange(w, dtype=np.int32), ids.shape).ravel()
            flat = ids.ravel().astype(np.int64)
            lo = np.full(self._lookup_size, w, np.int32)
            hi = np.full(self._lookup_size, -1, np.int32)
            np.minimum.at(lo, flat, cols)
            np.maximum.at(hi, flat, cols)
            self._columns = (lo, hi, w)
        lo, hi, w = self._columns
        covered = np.zeros(w, bool)
        for p in provinces:
            if p < len(lo) and hi[p] >= 0:
                covered[lo[p]:hi[p] + 1] = True
        if not covered.any():
            return 0.0
        if covered.all():
            return 1.0
        gaps = np.diff(np.flatnonzero(np.r_[covered, covered]))   # circular: longest empty run
        longest = int(gaps.max()) - 1 if len(gaps) else 0
        return (w - longest) / w

    # -- colours and flags
    def colour(self, tag: str) -> tuple[int, int, int]:
        return tuple(self.world.country_colours().get(tag) or (128, 128, 128))

    def ideologies(self) -> list[str]:
        out = []
        for path in sorted((self.world.root / "common/ideologies").glob("*.txt")):
            text, roots = self.world.docs.parsed(path.relative_to(self.world.root).as_posix())
            root = child(roots, "ideologies")
            out += [n.key for n in (root.children if root else []) if n.children is not None]
        return out

    def ruling(self, tag: str) -> str:
        path = self.world.countries.get(tag)
        if not path:
            return ""
        text = self.world.docs.text(path)
        politics = [n for n in parse(text) if n.key == "set_politics" and n.children]
        return scalar(text, politics[-1].children, "ruling_party") if politics else ""

    def flag(self, tag: str, ideology: str = "ruling") -> Image.Image | None:
        wanted = self.ruling(tag) if ideology == "ruling" else ideology
        candidates = [f"gfx/flags/{tag}_{wanted}.tga"] if wanted else []
        candidates.append(f"gfx/flags/{tag}.tga")
        candidates += [f"gfx/flags/{tag}_{i}.tga" for i in self.ideologies()]
        for path in candidates:
            blob = self.world.docs.binary(path)
            if blob:
                with Image.open(io.BytesIO(blob)) as im:
                    return im.convert("RGB")
        return None

    # -- batches
    def batch_tags(self, comp: Composition) -> tuple[list[str], dict[str, str]]:
        """Tags a batch generates, and the reason each other tag is left out."""
        skip = self.non_playable() if comp.exclude_space else set()
        excluded = set(comp.exclude)
        included = set(comp.include)
        needs_shape = bool(comp.dynamic_layers("shape"))
        needs_flag = bool(comp.dynamic_layers("flag")) or any(
            l.kind == "shape" and l.fill == "flag" and (l.fill_tag == BATCH_TAG or (l.dynamic and not l.fill_tag))
            for l in comp.layers)
        tags, skipped = [], {}
        if included:            # only the listed tags, in the order given; filters do not apply to them
            candidates = []
            for t in comp.include:
                if t not in self.world.country_paths:
                    skipped[t] = "unknown tag"
                elif t not in candidates:
                    candidates.append(t)
        else:
            candidates = self.all_tags()
        for tag in candidates:
            forced = tag in included
            if tag in excluded:
                skipped[tag] = "excluded"
                continue
            if tag in skip and not forced:
                skipped[tag] = "space or non-playable"
                continue
            provinces, source = self.territory(tag, cores_fallback=not comp.land_only or forced)
            if needs_shape or (not forced and (comp.exclude_elongated or comp.land_only)):
                if not provinces:
                    skipped[tag] = "no land" if comp.land_only and not forced else "no land or cores"
                    continue
                if not forced and comp.exclude_elongated and self.span(provinces) >= ELONGATED_SPAN:
                    skipped[tag] = "elongated"
                    continue
            if needs_flag and self.flag(tag) is None:
                skipped[tag] = "no flag"
                continue
            tags.append(tag)
        return tags, skipped


# ================================================================ fitting
def medallion_circle(background: np.ndarray) -> tuple[float, float, float]:
    """Centre and radius of the background's inner (reddish) disc, or a centred guess."""
    h, w = background.shape[:2]
    rgb = background[..., :3]
    disc = (rgb[..., 0] > rgb[..., 1] + 0.14) & (rgb[..., 0] > 0.31) & (background[..., 3] > 0.8)
    if disc.sum() < 0.05 * h * w:
        return w / 2, h / 2, min(w, h) * 0.3
    # largest 4-connected component
    seen = np.zeros_like(disc)
    best = None
    for sy, sx in zip(*np.where(disc)):
        if seen[sy, sx]:
            continue
        stack, comp = [(sy, sx)], []
        seen[sy, sx] = True
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < h and 0 <= nx < w and disc[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        if best is None or len(comp) > len(best):
            best = comp
    ys, xs = np.array(best).T
    radius = (xs.max() - xs.min() + 1) / 2
    return float(xs.min() + radius), float(ys.min() + radius), float(radius)


_fits: dict = {}


def fit(mask: np.ndarray, layer: Layer, canvas: tuple[int, int]) -> tuple[float, int, int, int]:
    """(angle, size, x, y): the shape's box centred on the fit circle, as large as fits
    inside it (grown by flow-out), rotation within ±max_rotation around layer.rotation.
    While the circle stays inside the icon, moving it by whole pixels cannot change the
    fit, so the search result is cached and shifted (dragging a shape stays fast)."""
    h, w = canvas
    r = layer.radius * (1 + layer.flow_out)
    if layer.x - r < 0 or layer.y - r < 0 or layer.x + r > w or layer.y + r > h:
        return _fit(mask, layer, canvas)
    bx, by = np.floor(layer.x), np.floor(layer.y)
    key = (hashlib.sha1(np.packbits(mask)).hexdigest(), mask.shape, layer.radius, layer.flow_out, layer.rotation,
           int(layer.max_rotation), layer.auto_fit, round(layer.x - bx, 4), round(layer.y - by, 4))
    bx, by = int(bx), int(by)
    key += (4 * max(h, w), bx % 2, by % 2)
    if key not in _fits:
        # Search on a small canvas round the circle, shifted by an even number of pixels in
        # each direction (Python's round() is parity-sensitive at .5; an even shift is exact).
        off = int(np.ceil(r)) + 2
        offx, offy = off + (off - bx) % 2, off + (off - by) % 2
        probe = Layer("shape", x=layer.x - bx + offx, y=layer.y - by + offy, radius=layer.radius,
                      flow_out=layer.flow_out, rotation=layer.rotation, max_rotation=layer.max_rotation,
                      auto_fit=layer.auto_fit)
        side = 2 * off + 4
        angle, size, x, y = _fit(mask, probe, (side, side), 4 * max(h, w))
        if len(_fits) > 64:
            _fits.pop(next(iter(_fits)))
        _fits[key] = (angle, size, x - offx, y - offy)
    angle, size, dx, dy = _fits[key]
    return angle, size, dx + bx, dy + by


def _fit(mask: np.ndarray, layer: Layer, canvas: tuple[int, int], top: int | None = None):
    h, w = canvas
    yy, xx = np.mgrid[:h, :w]
    r = layer.radius * (1 + layer.flow_out)
    area = (xx + 0.5 - layer.x) ** 2 + (yy + 0.5 - layer.y) ** 2 <= r ** 2
    small = mask.astype(np.float32)
    if max(mask.shape) > 240:
        k = 240 / max(mask.shape)
        small = resize_f(small, (max(1, round(mask.shape[1] * k)), max(1, round(mask.shape[0] * k))))

    def place(rot, size):
        k = size / max(rot.shape)
        sw, sh = max(1, round(rot.shape[1] * k)), max(1, round(rot.shape[0] * k))
        s = resize_f(rot, (sw, sh)) > 0.5
        x, y = round(layer.x - sw / 2), round(layer.y - sh / 2)
        canvas_mask = np.zeros(area.shape, bool)
        y0, x0, y1, x1 = max(y, 0), max(x, 0), min(y + sh, h), min(x + sw, w)
        if y0 < y1 and x0 < x1:
            canvas_mask[y0:y1, x0:x1] = s[y0 - y:y1 - y, x0 - x:x1 - x]
        spill = s.sum() - canvas_mask.sum() + (canvas_mask & ~area).sum()
        return spill <= OUTSIDE_TOLERANCE * s.sum(), s.sum(), x, y

    best = None
    step = ANGLE_STEP
    span = int(layer.max_rotation) if layer.auto_fit else 0
    for offset in range(-span, span + 1, step) if span else [0]:
        angle = layer.rotation + offset
        rot = rotated(small, angle)
        lo, hi = 4, top or 4 * max(h, w)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if place(rot, mid)[0]:
                lo = mid
            else:
                hi = mid
        ok, filled, x, y = place(rot, lo)
        score = filled * (1 - ANGLE_PENALTY * abs(offset))
        if ok and (best is None or score > best[0]):
            best = (score, angle, lo, x, y)
    if best is None:
        raise ValueError("the country does not fit the circle")
    return best[1:]


def manual_placement(mask: np.ndarray, layer: Layer) -> tuple[float, int, int, int]:
    rot = rotated(mask.astype(np.float32), layer.rotation)
    size = max(4, round(2 * layer.radius * (1 + layer.flow_out) * layer.scale))
    k = size / max(rot.shape)
    sw, sh = max(1, round(rot.shape[1] * k)), max(1, round(rot.shape[0] * k))
    return layer.rotation, size, round(layer.x - sw / 2), round(layer.y - sh / 2)


def reshaped(layer: Layer) -> bool:
    return bool(layer.stretch_x != 1 or layer.stretch_y != 1 or layer.skew)


def stretched_shape(mask: np.ndarray, placement, layer: Layer):
    """(mask, placement) of a fitted shape after the layer's stretch and skew, which act along
    the layer's own axes about the circle centre."""
    angle, size, _, _ = placement
    per_pixel = size / max(rotated(mask.astype(np.float32), angle).shape)      # icon pixels per mask pixel
    flat = rotated(mask.astype(np.float32), angle - layer.rotation)
    big = max(layer.stretch_x, layer.stretch_y)
    flat = resize_f(flat, (max(1, round(flat.shape[1] * layer.stretch_x / big)),
                           max(1, round(flat.shape[0] * layer.stretch_y / big))))
    flat = skewed(flat, layer.skew)
    final = rotated(flat, layer.rotation).shape
    size = max(1, round(per_pixel * big * max(final)))
    k = size / max(final)
    return flat, (layer.rotation, size, round(layer.x - max(1, round(final[1] * k)) / 2),
                  round(layer.y - max(1, round(final[0] * k)) / 2))


def dump_placement(mask: np.ndarray) -> tuple[float, int, int, int]:
    rot = crop_to_content(mask.astype(np.float32))
    size = SHAPE_DUMP_SIZE - 2 * SHAPE_DUMP_MARGIN
    k = size / max(rot.shape)
    sw, sh = max(1, round(rot.shape[1] * k)), max(1, round(rot.shape[0] * k))
    return 0, size, (SHAPE_DUMP_SIZE - sw) // 2, (SHAPE_DUMP_SIZE - sh) // 2


# ================================================================ shape rendering
class Textures:
    def __init__(self, grime_path: str, shading_path: str):
        self.grime = load_rgba(grime_path) if grime_path and Path(grime_path).is_file() else None
        self.shading = load_rgba(shading_path) if shading_path and Path(shading_path).is_file() else None
        self._ramp = None
        self._grime_cache = {}

    def ramp(self):
        """Plane fitted to the shading layer's alpha ramp (normalised to its box)."""
        if self._ramp is None and self.shading is not None:
            alpha = self.shading[..., 3]
            ys, xs = np.where(alpha > 0)
            lx0, lx1, ly0, ly1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            top = alpha.max()
            ramp = (alpha > 0.01 * top) & (alpha < 0.99 * top)
            ry, rx = np.where(ramp)
            basis = np.c_[np.ones(len(rx)), (rx - lx0) / (lx1 - lx0), (ry - ly0) / (ly1 - ly0)]
            plane, *_ = np.linalg.lstsq(basis, alpha[ramp], rcond=None)
            self._ramp = (plane, top, self.shading[alpha > 0][:, :3].mean(0))
        return self._ramp

    def grime_canvas(self, shape: tuple[int, int]) -> np.ndarray | None:
        """Grime extended over a supersampled canvas, keeping its pixel scale."""
        if self.grime is None:
            return None
        if shape not in self._grime_cache:
            layer = self.grime
            h, w = shape[0] // SS, shape[1] // SS
            lh, lw = layer.shape[:2]
            oy, ox = (h - lh) // 2, (w - lw) // 2
            canvas = np.zeros((h, w, 4), np.float32)
            sy0, sx0, dy0, dx0 = max(-oy, 0), max(-ox, 0), max(oy, 0), max(ox, 0)
            ch, cw = min(lh - sy0, h - dy0), min(lw - sx0, w - dx0)
            canvas[dy0:dy0 + ch, dx0:dx0 + cw] = layer[sy0:sy0 + ch, sx0:sx0 + cw]
            ys, xs = np.where(canvas[..., 3] > 0.99)
            cx, cy = (xs.min() + xs.max() + 1) // 2, (ys.min() + ys.max() + 1) // 2
            half = int(min(xs.max() - xs.min(), ys.max() - ys.min()) / 2 / np.sqrt(2)) - 1
            patch = canvas[cy - half:cy + half, cx - half:cx + half, :3]
            size = 2 * half
            rng = np.random.default_rng(0)
            full = np.zeros((h, w, 3), np.float32)
            for ty in range((cy - half) % size - size, h, size):
                for tx in range((cx - half) % size - size, w, size):
                    tile = np.rot90(patch, int(rng.integers(4)))
                    if rng.integers(2):
                        tile = tile[:, ::-1]
                    y0, x0, y1, x1 = max(ty, 0), max(tx, 0), min(ty + size, h), min(tx + size, w)
                    full[y0:y1, x0:x1] = tile[y0 - ty:y1 - ty, x0 - tx:x1 - tx]
            a = canvas[..., 3:4]
            full = canvas[..., :3] * a + full * (1 - a)
            self._grime_cache[shape] = resize_rgba(full, (shape[1], shape[0]))
        return self._grime_cache[shape]


def render_shape(mask, placement, canvas, fill_rgb=None, fill_flag=None, layer: Layer | None = None,
                 textures: Textures | None = None, cut: np.ndarray | None = None) -> np.ndarray:
    """Straight RGBA (canvas size) of one shaded country shape."""
    angle, size, x, y = placement
    H, W = canvas[0] * SS, canvas[1] * SS
    rot = rotated(mask.astype(np.float32), angle)
    k = size * SS / max(rot.shape)
    sw, sh = max(1, round(rot.shape[1] * k)), max(1, round(rot.shape[0] * k))
    shp = resize_f(rot, (sw, sh))
    shp = np.clip((blur(shp, EDGE_SMOOTHING * SS) - 0.5) * 2.5 + 0.5, 0, 1)
    A = np.zeros((H, W), np.float32)
    ox, oy = x * SS, y * SS
    y0, x0, y1, x1 = max(oy, 0), max(ox, 0), min(oy + sh, H), min(ox + sw, W)
    if y0 >= y1 or x0 >= x1:
        return np.zeros(canvas + (4,), np.float32)
    A[y0:y1, x0:x1] = shp[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    ys, xs = np.where(A > 0.5)
    if not len(xs):
        return np.zeros(canvas + (4,), np.float32)
    box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)

    t = np.clip((np.arange(H)[:, None] - box[1]) / max(1, box[3] - box[1]), 0, 1)
    L = GRADIENT_TOP + (GRADIENT_BOTTOM - GRADIENT_TOP) * np.broadcast_to(t, A.shape)
    sigma = 0.8 * SS
    gy, gx = np.gradient(blur(A, sigma))
    L = np.clip(L + BEVEL_STRENGTH * np.clip((gx + gy) * 0.707 * sigma * 2.5, -1, 1), 0, 1)

    if fill_flag is not None:      # flag stretched to cover the shape's box, lit by the shading
        bw, bh = box[2] - box[0], box[3] - box[1]
        fw, fh = fill_flag.size
        s = max(bw / fw, bh / fh)
        im = fill_flag.resize((max(1, round(fw * s)), max(1, round(fh * s))), Image.BICUBIC)
        left, top = (im.width - bw) // 2, (im.height - bh) // 2
        im = im.crop((left, top, left + bw, top + bh))
        flag = np.zeros((H, W, 3), np.float32)
        flag[box[1]:box[3], box[0]:box[2]] = np.asarray(im.convert("RGB")).astype(np.float32) / 255
        rgb = np.clip(flag * (0.6 + 0.6 * L[..., None]), 0, 1)
    else:
        c = np.array(fill_rgb or (128, 128, 128), np.float32) / 255
        L = np.clip(L + (luminance(c) - 0.5) * COLOR_LIGHTNESS, 0, 1)
        rgb = np.clip(L[..., None] + (c - luminance(c)) * TINT_SATURATION, 0, 1)

    if textures is not None and (layer is None or layer.shading) and textures.ramp() is not None:
        plane, top, shade_rgb = textures.ramp()
        yy, xx = np.mgrid[:H, :W]
        u, v = (xx - box[0]) / max(1, box[2] - box[0]), (yy - box[1]) / max(1, box[3] - box[1])
        sa = np.clip(plane[0] + plane[1] * u + plane[2] * v, 0, top)[..., None]
        sa = sa * (layer.shading_strength if layer else 1.0)
        rgb = rgb * (1 - sa) + shade_rgb * sa
    if textures is not None and (layer is None or layer.grime):
        grime = textures.grime_canvas((H, W))
        if grime is not None:
            g = layer.grime_opacity if layer else 0.55
            rgb = rgb * (1 - g) + overlay_blend(rgb, grime) * g
    if layer is not None and colour_adjusted(layer):
        rgb = adjust_colour(rgb, layer)

    if cut is not None:                                # mask cut before the outline: outline follows it
        A = A * (1 - cut)
    if layer is None or layer.outline:
        outline, shadow = edge_and_shadow(A, layer.outline_width if layer else 1.0,
                                          layer.outline_strength if layer else 1.0)
    else:
        outline = shadow = np.zeros_like(A)
    o_rgb = np.array(OUTLINE_RGB, np.float32) / 255
    prgb = o_rgb * outline[..., None]               # premultiplied
    pa = shadow * (1 - outline) + outline
    prgb = prgb * (1 - A[..., None]) + rgb * A[..., None]
    pa = pa * (1 - A) + A
    return downsample(prgb, pa)


# ================================================================ flag templates
def perspective_unit_square(quad) -> np.ndarray:
    """3x3 matrix mapping (0,0),(1,0),(1,1),(0,1) to the quad's corners."""
    src = [(0, 0), (1, 0), (1, 1), (0, 1)]
    a, b = [], []
    for (u, v), (x, y) in zip(src, quad):
        a.append([u, v, 1, 0, 0, 0, -u * x, -v * x]); b.append(x)
        a.append([0, 0, 0, u, v, 1, -u * y, -v * y]); b.append(y)
    h = np.linalg.solve(np.array(a, float), np.array(b, float))
    return np.append(h, 1).reshape(3, 3)


def bezier_patch(points: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Bicubic Bezier patch over 4x4 row-major control points."""
    def bern(t):
        return np.stack([(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t ** 2 * (1 - t), t ** 3], -1)
    bu, bv = bern(u), bern(v)
    grid = points.reshape(4, 4, 2)
    return np.einsum("...i,...j,jik->...k", bu, bv, grid)


def puppet(points: np.ndarray, original: np.ndarray, deformed: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    """Move points with a Puppet Warp triangle mesh (nearest triangle outside the mesh)."""
    a, b, c = original[triangles[:, 0]], original[triangles[:, 1]], original[triangles[:, 2]]
    v0, v1 = b - a, c - a
    d00, d01, d11 = (v0 * v0).sum(1), (v0 * v1).sum(1), (v1 * v1).sum(1)
    den = d00 * d11 - d01 ** 2
    den[den == 0] = 1e-9
    p = points[:, None, :] - a[None]
    d20, d21 = (p * v0[None]).sum(2), (p * v1[None]).sum(2)
    w1 = (d11 * d20 - d01 * d21) / den
    w2 = (d00 * d21 - d01 * d20) / den
    w0 = 1 - w1 - w2
    best = np.argmax(np.minimum(np.minimum(w0, w1), w2), axis=1)
    i = np.arange(len(points))
    t = triangles[best]
    return (deformed[t[:, 0]] * w0[i, best, None] + deformed[t[:, 1]] * w1[i, best, None]
            + deformed[t[:, 2]] * w2[i, best, None])


class FlagTemplate:
    GRID = 40

    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.spec = json.loads((self.folder / "template.json").read_text(encoding="utf-8"))
        self.name = self.spec["name"]
        self.size = tuple(self.spec["size"])
        self.base = load_rgba(self.folder / self.spec["base"]) if self.spec.get("base") else None
        self.overlay = load_rgba(self.folder / self.spec["overlay"]) if self.spec.get("overlay") else None
        self.clip_mask = load_rgba(self.folder / self.spec["clip_mask"])[..., 3] if self.spec.get("clip_mask") else None
        self._uv = {}

    def forward(self, u: np.ndarray, v: np.ndarray) -> np.ndarray:
        """Flag (u, v) in [0,1] -> template pixel coordinates."""
        m = self.spec["mapping"]
        if m["kind"] == "rect":
            x0, y0, x1, y1 = m["rect"]
            return np.stack([x0 + u * (x1 - x0), y0 + v * (y1 - y0)], -1)
        sw, sh = m["source_size"]
        if m["kind"] == "mesh":
            p = bezier_patch(np.array(m["mesh"], float), u, v) / np.array([sw, sh])
        else:
            p = np.stack([u, v], -1)
        h = perspective_unit_square(m["quad"])
        q = np.concatenate([p, np.ones(p.shape[:-1] + (1,))], -1) @ h.T
        out = q[..., :2] / q[..., 2:3]
        if "puppet" in m:
            pp = m["puppet"]
            flat = puppet(out.reshape(-1, 2), np.array(pp["original"]), np.array(pp["deformed"]),
                          np.array(pp["triangles"]))
            out = flat.reshape(out.shape)
        return out

    def uv_map(self, scale: float, mirror: bool):
        """(U, V, cover) at SS x the scaled template size, cached."""
        key = (round(scale, 3), mirror)
        if key not in self._uv:
            W, H = max(1, round(self.size[0] * scale)) * SS, max(1, round(self.size[1] * scale)) * SS
            n = self.GRID
            g = np.linspace(0, 1, n + 1)
            uu, vv = np.meshgrid(g, g)
            pts = self.forward(uu, vv)
            if mirror:
                pts[..., 0] = self.size[0] - pts[..., 0]
            pts = pts * scale * SS
            U = np.zeros((H, W), np.float32)
            V = np.zeros((H, W), np.float32)
            C = np.zeros((H, W), np.float32)
            for j in range(n):
                for i in range(n):
                    for tri in (((j, i), (j, i + 1), (j + 1, i + 1)), ((j, i), (j + 1, i + 1), (j + 1, i))):
                        P = np.array([pts[a, b] for a, b in tri])
                        T = np.array([(uu[a, b], vv[a, b]) for a, b in tri])
                        x0, y0 = np.floor(P.min(0)).astype(int)
                        x1, y1 = np.ceil(P.max(0)).astype(int) + 1
                        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
                        if x0 >= x1 or y0 >= y1:
                            continue
                        yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
                        v0, v1 = P[1] - P[0], P[2] - P[0]
                        den = v0[0] * v1[1] - v1[0] * v0[1]
                        if abs(den) < 1e-9:
                            continue
                        px, py = xx - P[0][0], yy - P[0][1]
                        w1 = (px * v1[1] - v1[0] * py) / den
                        w2 = (v0[0] * py - px * v0[1]) / den
                        w0 = 1 - w1 - w2
                        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
                        if not inside.any():
                            continue
                        sub = (slice(y0, y1), slice(x0, x1))
                        U[sub] = np.where(inside, w0 * T[0, 0] + w1 * T[1, 0] + w2 * T[2, 0], U[sub])
                        V[sub] = np.where(inside, w0 * T[0, 1] + w1 * T[1, 1] + w2 * T[2, 1], V[sub])
                        C[sub] = np.maximum(C[sub], inside)
            bare = self._bare(W, H, scale, mirror)
            C[bare] = 0
            if self.base is not None and self.spec.get("flag_blend") == "multiply":
                self._close_cloth_gaps(U, V, C, scale, mirror, bare)
            self._uv[key] = (U, V, C)
        return self._uv[key]

    def _bare(self, W, H, scale, mirror):
        """Pixels the flag must never tint: the template's "bare" segments (the pole),
        each {"from": [x, y], "to": [x, y], "width": px} in template pixels."""
        bare = np.zeros((H, W), bool)
        if not self.spec.get("bare"):
            return bare
        yy, xx = np.mgrid[0:H, 0:W] + 0.5
        xx, yy = xx / (scale * SS), yy / (scale * SS)
        if mirror:
            xx = self.size[0] - xx
        for seg in self.spec["bare"]:
            a, b = np.array(seg["from"], float), np.array(seg["to"], float)
            d = b - a
            s = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / (d @ d), 0, 1)
            bare |= np.hypot(xx - a[0] - s * d[0], yy - a[1] - s * d[1]) <= seg["width"] / 2
        return bare

    def _close_cloth_gaps(self, U, V, C, scale, mirror, bare=None, reach: int = 3):
        """Extend the flag a few pixels into base cloth it leaves uncovered (thin bright
        slivers along the edges), never from the hoist edge or into bare pixels, so the
        pole stays bare."""
        H, W = C.shape
        base = self.base[:, ::-1] if mirror else self.base
        cloth = resize_f(base[..., 3], (W, H), Image.BILINEAR) > 0.3
        if bare is not None:
            cloth &= ~bare
        for _ in range(reach * SS):
            todo = cloth & (C == 0)
            if not todo.any():
                break
            grown = False
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                src_c, src_u, src_v = shift(C, dy, dx), shift(U, dy, dx), shift(V, dy, dx)
                take = todo & (src_c > 0) & (src_u > 0.05)
                if take.any():
                    U[take], V[take], C[take] = src_u[take], src_v[take], 1.0
                    todo &= ~take
                    grown = True
            if not grown:
                break

    def render(self, flag: Image.Image, scale: float = 1.0, mirror: bool = False,
               mirror_artwork: bool = False) -> np.ndarray:
        """Straight RGBA at the scaled template size."""
        U, V, C = self.uv_map(scale, mirror)
        H, W = C.shape
        f = np.asarray(flag.convert("RGB")).astype(np.float32) / 255
        fh, fw = f.shape[:2]
        uu = (1 - U) if (mirror and not mirror_artwork) else U
        x = np.clip(uu * fw - 0.5, 0, fw - 1)
        y = np.clip(V * fh - 0.5, 0, fh - 1)
        x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
        x1, y1 = np.minimum(x0 + 1, fw - 1), np.minimum(y0 + 1, fh - 1)
        ax, ay = (x - x0)[..., None], (y - y0)[..., None]
        sample = (f[y0, x0] * (1 - ax) * (1 - ay) + f[y0, x1] * ax * (1 - ay)
                  + f[y1, x0] * (1 - ax) * ay + f[y1, x1] * ax * ay)

        def scaled(layer):
            if layer is None:
                return None
            if mirror:
                layer = layer[:, ::-1]
            return resize_rgba(layer, (W, H))
        base, top = scaled(self.base), scaled(self.overlay)
        op = float(self.spec.get("flag_opacity", 1.0))
        clip = self.spec.get("clip", "none")
        if self.spec.get("flag_blend") == "multiply" and base is not None:
            mix = 1 - op * C[..., None] + op * C[..., None] * sample
            rgb, a = base[..., :3] * mix, base[..., 3]
        else:
            cover = C * op
            if clip == "mask" and self.clip_mask is not None:
                cm = self.clip_mask[:, ::-1] if mirror else self.clip_mask
                cover = cover * resize_f(cm, (W, H))
            if base is not None:
                a = cover + base[..., 3] * (1 - cover)
                rgb = np.where(a[..., None] > 0, (sample * cover[..., None] + base[..., :3] * base[..., 3:4]
                                                  * (1 - cover[..., None])) / np.maximum(a[..., None], 1e-6), 0)
            else:
                rgb, a = sample, cover
        if top is not None:
            ta = top[..., 3:4]
            na = ta[..., 0] + a * (1 - ta[..., 0])
            rgb = np.where(na[..., None] > 0, (top[..., :3] * ta + rgb * a[..., None] * (1 - ta))
                           / np.maximum(na[..., None], 1e-6), 0)
            a = na
        return downsample(rgb * a[..., None], a)


_templates: dict[str, FlagTemplate] = {}


def flag_template(name: str) -> FlagTemplate:
    if name not in _templates:
        _templates[name] = FlagTemplate(TEMPLATE_DIR / name)
    return _templates[name]


def template_names() -> list[str]:
    return sorted(p.parent.name for p in TEMPLATE_DIR.glob("*/template.json"))


# ================================================================ composition rendering
class Renderer:
    """Renders a composition; caches images, textures and territory masks."""

    def __init__(self, data: MapData):
        self.data = data
        self._images = {}
        self._masks = {}
        self._textures = {}
        self._layers = {}           # rendered layer results, keyed by every input

    def image(self, path: str) -> np.ndarray:
        p = Path(path)
        key = (str(p), p.stat().st_mtime if p.is_file() else 0)
        if key not in self._images:
            self._images[key] = load_rgba(p)
        return self._images[key]

    def textures(self, comp: Composition) -> Textures:
        key = (comp.grime_texture, comp.shading_texture)
        if key not in self._textures:
            self._textures[key] = Textures(*key)
        return self._textures[key]

    def shape_mask(self, layer: Layer, tag: str | None, land_only: bool = False):
        if layer.dynamic:
            provinces, _ = self.data.territory(tag, cores_fallback=not land_only)
            key = ("tag", tag, land_only)
        elif layer.states:
            provinces = self.data.state_territory(layer.states)
            key = ("states", tuple(sorted(layer.states)))
        else:
            provinces, _ = self.data.territory(layer.tag)
            key = ("tag", layer.tag, False)
        key += (self.data.world.docs.revision,)
        if key not in self._masks:
            self._masks[key] = self.data.mask(provinces)[0]
        return self._masks[key]

    def layer_tag(self, layer: Layer, tag: str | None) -> str:
        if layer.dynamic:
            return tag or ""
        if layer.kind == "shape" and layer.states:
            return self.data.largest_owner(layer.states)
        return layer.tag

    def render(self, comp: Composition, tag: str | None = None, dumps: bool = False):
        """Return (icon image, {layer index: north-up shape image}) for one tag."""
        w, h = icon_type(comp.icon_type).size
        canvas = (h, w)
        out = np.zeros((h, w, 4), np.float32)
        if comp.background:                         # centred; shrunk only if larger than the icon
            bg = self.image(comp.background)
            if bg.shape[0] > h or bg.shape[1] > w:
                k = min(w / bg.shape[1], h / bg.shape[0])
                bg = resize_rgba(bg, (max(1, round(bg.shape[1] * k)), max(1, round(bg.shape[0] * k))), Image.LANCZOS)
            over(out, bg, (w - bg.shape[1]) // 2, (h - bg.shape[0]) // 2)
        shapes = {}
        for index, layer in enumerate(comp.layers):
            if not layer.visible:
                continue
            ltag = self.layer_tag(layer, tag)
            if layer.kind in ("image", "flag", "text", "draw"):
                if layer.kind == "flag" and not ltag or layer_art.is_empty(layer):
                    continue
                if layer.kind == "image":
                    p = Path(layer.image)
                    key = ("image", str(p), p.stat().st_mtime if p.is_file() else 0)
                elif layer.kind == "flag":
                    key = ("flag", ltag, layer.ideology, layer.template, layer.mirror_artwork,
                           self.data.world.docs.revision)
                elif layer.kind == "text":
                    key = ("text", layer.text, layer.font, layer.font_size, layer.align, layer.color)
                else:
                    key = ("draw", json.dumps(layer.strokes))
                key += (layer.scale, layer.stretch_x, layer.stretch_y, layer.skew, layer.mirror, layer.angle,
                        layer.hue, layer.tint_color, layer.tint_strength)
                geo = self.geometry(layer)
                if key not in self._layers:
                    if layer.kind == "image":
                        img = self.image(layer.image)
                        if (img.shape[1], img.shape[0]) != geo[2:4]:
                            img = resize_rgba(img, geo[2:4])
                        if layer.mirror:
                            img = img[:, ::-1]
                    elif layer.kind in ("text", "draw"):
                        img = layer_art.render(layer, geo[2:4], SS)
                        if layer.mirror:
                            img = img[:, ::-1]
                    else:
                        flag = self.data.flag(ltag, layer.ideology)
                        if flag is None:
                            raise ValueError(f"{ltag} has no flag")
                        img = flag_template(layer.template).render(
                            flag, layer.scale * max(layer.stretch_x, layer.stretch_y), layer.mirror,
                            layer.mirror_artwork)
                        if layer.stretch_x != layer.stretch_y:
                            img = through_alpha(img, lambda a: resize_f(a, geo[2:4]))
                    if colour_adjusted(layer):
                        img = np.dstack([adjust_colour(img[..., :3], layer), img[..., 3]]).astype(np.float32)
                    if layer.skew:
                        img = through_alpha(img, lambda a: skewed(a, layer.skew))
                    self._remember(key, rotate_rgba(img, layer.angle))
                img = self._layers[key]
                cx, cy, _, _, _ = geo                        # rotation and outline keep the centre fixed
                line = (layer.outline_width, layer.outline_strength)
                traced = layer.outline and layer.mask and layer.mask_outline     # outline follows the cut
                if layer.outline and not traced:             # cached: moving the layer reuses it
                    okey = key + ("outline",) + line
                    if okey not in self._layers:
                        self._remember(okey, outlined(img, *line))
                    img = self._layers[okey]
                x0, y0 = round(cx - img.shape[1] / 2), round(cy - img.shape[0] / 2)
                if not layer.mask and not layer.shadow:
                    over(out, img, x0, y0, layer.opacity)
                    continue
                m = shadow_margin(layer) if layer.shadow and not layer.mask else 0
                full = np.zeros((h + 2 * m, w + 2 * m, 4), np.float32)
                over(full, img, x0 + m, y0 + m)
                if layer.mask:
                    _, hide = mask_levels(layer, canvas, geo)
                    full[..., 3] *= 1 - hide
                    if traced:                               # cut first, then outline the cut edge
                        p = OUTLINE_PAD + int(np.ceil(max(layer.outline_width, 0)))
                        full = outlined(full, *line)[p:p + canvas[0], p:p + canvas[1]]
                if layer.shadow:
                    over(out, cast_shadow(full[..., 3], m, layer), 0, 0, layer.opacity)
                over(out, full[m:m + h, m:m + w], 0, 0, layer.opacity)
            elif layer.kind == "shape":
                if not ltag and not layer.states:
                    continue
                params = asdict(layer)
                params.pop("opacity"); params.pop("visible"); params.pop("name")
                params["mask"] = hashlib.sha1(layer.mask.encode()).hexdigest() if layer.mask else ""
                follows_batch = layer.dynamic or (layer.fill == "flag" and layer.fill_tag == BATCH_TAG)
                key = ("shape", json.dumps(params, sort_keys=True), tag if follows_batch else None, ltag,
                       comp.grime_texture, comp.shading_texture, comp.land_only, canvas, dumps,
                       self.data.world.docs.revision)
                if key in self._layers:
                    img, dump, shade = self._layers[key]
                    if shade is not None:
                        over(out, shade, 0, 0, layer.opacity)
                    over(out, img, 0, 0, layer.opacity)
                    if dump is not None:
                        shapes[index] = dump
                    continue
                mask = self.shape_mask(layer, tag, comp.land_only and tag not in comp.include)
                if layer.mirror:
                    mask = mask[:, ::-1]
                fill_rgb = fill_flag = None
                if layer.fill == "flag":
                    flag_tag = (tag if layer.fill_tag == BATCH_TAG else layer.fill_tag) or ltag
                    if not flag_tag:
                        continue
                    fill_flag = self.data.flag(flag_tag, layer.ideology)
                    if fill_flag is None:
                        raise ValueError(f"{flag_tag} has no flag")
                elif layer.fill == "custom":
                    fill_rgb = hex_rgb(layer.color)
                else:
                    fill_rgb = self.data.colour(ltag)
                place = fit(mask, layer, canvas) if layer.auto_fit else manual_placement(mask, layer)
                textures = self.textures(comp)
                cut = mask_levels(layer, canvas, self.geometry(layer)) if layer.mask else None
                placed_mask = mask
                if reshaped(layer):
                    placed_mask, place = stretched_shape(mask, place, layer)
                img = render_shape(placed_mask, place, canvas, fill_rgb, fill_flag, layer, textures,
                                   cut=cut[0] if cut and layer.mask_outline else None)
                if cut is not None and not layer.mask_outline:
                    img[..., 3] *= 1 - cut[1]
                shade = cast_shadow(img[..., 3], 0, layer) if layer.shadow else None
                if shade is not None:
                    over(out, shade, 0, 0, layer.opacity)
                over(out, img, 0, 0, layer.opacity)
                dump = None
                if dumps:
                    dump = shapes[index] = to_image(render_shape(mask, dump_placement(mask),
                                                                 (SHAPE_DUMP_SIZE, SHAPE_DUMP_SIZE),
                                                                 fill_rgb, fill_flag, layer, textures))
                self._remember(key, (img, dump, shade))
        return to_image(out), shapes

    def geometry(self, layer: Layer) -> tuple[float, float, float, float, float]:
        """(centre x, centre y, width, height, angle) of a layer, in icon pixels.
        Shape: the box of the (stretched) fit circle. Others: the scaled box before skew and
        rotation (x, y = its top-left)."""
        if layer.kind == "shape":
            d = 2 * layer.radius
            return layer.x, layer.y, d * layer.stretch_x, d * layer.stretch_y, layer.rotation
        if layer.kind == "image":
            img = self.image(layer.image)
            w, h = img.shape[1], img.shape[0]
        elif layer.kind == "flag":
            w, h = flag_template(layer.template).size
        else:
            w, h = layer_art.native_size(layer)
        w = max(1, round(w * layer.scale * layer.stretch_x))
        h = max(1, round(h * layer.scale * layer.stretch_y))
        return layer.x + w / 2, layer.y + h / 2, w, h, layer.angle

    def _remember(self, key, result, limit: int = 64):
        if len(self._layers) >= limit:
            self._layers.pop(next(iter(self._layers)))
        self._layers[key] = result


# ================================================================ output
def check_name(name: str) -> str:
    name = name.strip()
    if not NAME_PATTERN.fullmatch(name):
        raise ValueError("Use only letters, digits and underscores.")
    return name


def output_dir(folder: str = DEFAULT_FOLDER, kind: str = "focus") -> str:
    """<type root>/<folder> (one folder level, e.g. KUS); an empty folder is the root itself."""
    root = icon_type(kind).root
    return f"{root}/{check_name(folder)}" if folder else root


def goal_folders(world, kind: str = "focus") -> list[str]:
    """Folders inside the icon type's root, existing on disk or created by drafts."""
    rel = icon_type(kind).root
    root = world.root / rel
    found = {p.name for p in root.iterdir() if p.is_dir()} if root.is_dir() else set()
    found |= {p[len(rel) + 1:].split("/")[0] for p in world.docs.drafts
              if p.startswith(rel + "/") and p.count("/") > rel.count("/") + 1}
    return sorted(found, key=str.casefold)


def base_name(name: str, kind: str = "focus") -> str:
    """The file name part of a sprite name (drops the type's prefix/suffix if typed too)."""
    name = check_name(name)
    spec = icon_type(kind)
    if spec.prefix and name.lower().startswith(spec.prefix.lower()):
        name = check_name(name[len(spec.prefix):])
    if spec.suffix and name.lower().endswith(spec.suffix.lower()):
        name = check_name(name[:-len(spec.suffix)])
    return name


def sprite_name(name: str, kind: str = "focus") -> str:
    """The sprite the game looks up for a file name: prefix + name + suffix."""
    spec = icon_type(kind)
    return spec.prefix + base_name(name, kind) + spec.suffix


def batch_outputs(group: str, tags, folder: str = DEFAULT_FOLDER, kind: str = "focus") -> list[tuple[str, str, str]]:
    """(tag, sprite name, texture path) for a batch: <root>/<folder>/<group>/LOK_<group>_<TAG>.tga."""
    group = check_name(group)
    base = output_dir(folder, kind)
    return [(t, sprite_name(f"LOK_{group}_{t}", kind), f"{base}/{group}/LOK_{group}_{t}.tga") for t in tags]


def bespoke_output(name: str, folder: str = DEFAULT_FOLDER, kind: str = "focus") -> tuple[str, str]:
    """(sprite name, texture path): <root>/<folder>/<name>.tga, sprite = prefix + name + suffix."""
    name = base_name(name, kind)
    return sprite_name(name, kind), f"{output_dir(folder, kind)}/{name}.tga"


def portrait_outputs(name: str) -> list[tuple[str, str]]:
    """(sprite, texture) of a portrait pair made outside the mod, large then small:
    gfx/leaders/<large|small>_portraits/<TAG>/<name>.tga, TAG from a TAG_ name prefix (else GEN)."""
    name = base_name(name, "portrait")
    match = re.match(r"([A-Z]{3})_", name)
    tag = match.group(1) if match else "GEN"
    sprite = icon_type("portrait").prefix + name
    return [(sprite, f"gfx/leaders/large_portraits/{tag}/{name}.tga"),
            (sprite + "_Small", f"gfx/leaders/small_portraits/{tag}/{name}.tga")]


def tga_bytes(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.convert("RGBA").save(buf, format="TGA")
    return buf.getvalue()


def dds_bytes(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.convert("RGBA").save(buf, format="DDS")
    return buf.getvalue()


SHINE_ANIMATION = (
    "\t\tanimation = {{\n"
    "\t\t\tanimationmaskfile = \"{texture}\"\n"
    "\t\t\tanimationtexturefile = \"gfx/interface/goals/shine_overlay.dds\"\n"
    "\t\t\tanimationrotation = {rotation}\n"
    "\t\t\tanimationlooping = no\n"
    "\t\t\tanimationtime = 0.75\n"
    "\t\t\tanimationdelay = 0\n"
    "\t\t\tanimationblendmode = \"add\"\n"
    "\t\t\tanimationtype = \"scrolling\"\n"
    "\t\t\tanimationrotationoffset = {{ x = 0.0 y = 0.0 }}\n"
    "\t\t\tanimationtexturescale = {{ x = 1.0 y = 1.0 }}\n"
    "\t\t}}\n"
)


def sprite_blocks(name: str, texture: str, shine: bool = True) -> str:
    plain = f"\tSpriteType = {{\n\t\tname = \"{name}\"\n\t\ttexturefile = \"{texture}\"\n\t}}\n"
    if not shine:
        return plain + "\n"
    return (plain
            + f"\tSpriteType = {{\n\t\tname = \"{name}_shine\"\n\t\ttexturefile = \"{texture}\"\n"
            "\t\teffectFile = \"gfx/FX/buttonstate.lua\"\n"
            + SHINE_ANIMATION.format(texture=texture, rotation="-90.0")
            + SHINE_ANIMATION.format(texture=texture, rotation="90.0")
            + "\t\tlegacy_lazy_load = no\n\t}\n\n")


def sprite_names(text: str) -> list[str]:
    return re.findall(r'\bname\s*=\s*"([^"]+)"', re.sub(r"#[^\n]*", "", text))


def remove_sprites(text: str, names) -> tuple[str, list[tuple[str, str]]]:
    """Drop SpriteType blocks whose name is in `names` (case-insensitive).
    Returns the new text (same line endings) and the removed (name, texture) pairs."""
    newline = "\r\n" if "\r\n" in text else "\n"
    body = text.replace("\r\n", "\n")
    wanted = {n.lower() for n in names}
    root = child(parse(body), "spriteTypes") if body.strip() else None
    if root is None:
        return text, []
    cuts, removed = [], []
    for node in root.children:
        if node.key.lower() == "spritetype" and node.children:
            name = scalar(body, node.children, "name")
            if name.lower() in wanted:
                start = body.rfind("\n", 0, node.start) + 1
                end = node.end
                while end < len(body) and body[end] in " \t":
                    end += 1
                if body.startswith("\n", end):
                    end += 1
                cuts.append((start, end))
                removed.append((name, scalar(body, node.children, "texturefile")))
    for start, end in sorted(cuts, reverse=True):
        body = body[:start] + body[end:]
    return body.replace("\n", newline), removed


def merge_sprites(text: str, sprites: list[tuple[str, str]], shine: bool = True) -> str:
    """Replace (case-insensitive) or append plain (+ _shine) sprites, keeping everything else.
    A new file gets CRLF line endings like the mod's other sprite files."""
    newline = "\r\n" if "\r\n" in text or not text.strip() else "\n"
    body, _ = remove_sprites(text, [n for s, _ in sprites for n in (s, s + "_shine")])
    body = body.replace("\r\n", "\n")
    if not body.strip():
        body = "spriteTypes = {\n}\n"
    root = child(parse(body), "spriteTypes")
    if root is None:
        raise ValueError("The sprite file has no spriteTypes block")
    close = body.rfind("}", 0, root.end)
    insert = "".join(sprite_blocks(n, t, shine) for n, t in sprites)
    before = body[:close]
    if not before.endswith("\n"):
        before += "\n"
    body = before + insert + body[close:]
    body = re.sub(r"\n{3,}", "\n\n", body)
    return body.replace("\n", newline)


def write_outside(items, name: str, kind: str = "focus") -> Path:
    """Write (sprite, mod-relative texture path, image) items into
    generated_icons/<name>/ using the mod's folder layout (copy its contents into the
    mod as they are), plus a standalone interface/<name>.gfx with their sprites.
    The folder is emptied first, so a regenerated batch leaves no stale icons."""
    folder = OUTSIDE_DIR / check_name(name)
    if folder.is_dir():
        shutil.rmtree(folder)
    for sprite, path, image in items:
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(tga_bytes(image))
    spec = icon_type(kind)
    gfx = folder / "interface" / f"{Path(spec.gfx).stem}_{name}.gfx"
    gfx.parent.mkdir(parents=True, exist_ok=True)
    gfx.write_bytes(merge_sprites("", [(s, p) for s, p, _ in items], spec.shine).encode("utf-8"))
    return folder


def sprite_textures(world) -> dict[str, tuple[str, str]]:
    """{lower-case sprite name: (.gfx file, texture)} for every simple sprite in the mod."""
    out = {}
    block = re.compile(r'spriteType\s*=\s*\{([^{}]*)\}', re.I)
    for path in gfx_files(world):
        text = re.sub(r"#[^\n]*", "", world.docs.text(path))
        for m in block.finditer(text):
            name = re.search(r'\bname\s*=\s*"?([^"\s}]+)', m.group(1))
            tex = re.search(r'\btexturefile\s*=\s*"?([^"\s}]+)', m.group(1), re.I)
            if name:
                out[name.group(1).lower()] = (path, tex.group(1) if tex else "")
    return out


def gfx_files(world) -> list[str]:
    paths = {p.relative_to(world.root).as_posix() for p in (world.root / "interface").glob("*.gfx")}
    paths |= {p for p in world.docs.drafts if p.startswith("interface/") and p.endswith(".gfx")}
    return sorted(p for p in paths if world.docs.binary(p) is not None)


def sprite_collisions(world, names, own_file: str = GFX_FILE) -> set[str]:
    """Names (case-insensitive) already used by sprites in other interface/*.gfx files."""
    used = set()
    for p in set(gfx_files(world)) - {own_file}:
        used |= {n.lower() for n in sprite_names(world.docs.text(p))}
    return {n for s in names for n in (s, s + "_shine") if n.lower() in used}


def plan_replacement(world, sprites: list[tuple[str, str]], stale_prefix: str = "",
                     own_file: str = GFX_FILE, shine: bool = True) -> dict:
    """What writing `sprites` (name, texture) into the mod changes, without duplicates:
      own_text   - the sprite file with same-named sprites replaced (and, with stale_prefix,
                   every other sprite starting with it removed);
      other_text - {other .gfx: text without the same-named sprites};
      deletes    - old icon files no sprite uses any more (never one being written);
      replaced, elsewhere, stale - names for the confirmation message."""
    names = [n for s, _ in sprites for n in (s, s + "_shine")]
    own = world.docs.text(own_file)
    keep_lower = {n.lower() for n in names}
    stale = []
    if stale_prefix:
        stale = [n for n in sprite_names(own)
                 if n.lower().startswith(stale_prefix.lower()) and n.lower() not in keep_lower]
    stripped, removed = remove_sprites(own, names + stale)
    own_text = merge_sprites(stripped, sprites, shine)
    other_text, elsewhere = {}, {}
    for path in gfx_files(world):
        if path == own_file:
            continue
        text = world.docs.text(path)
        new, gone = remove_sprites(text, names)
        if gone:
            other_text[path] = new
            removed += gone
            elsewhere[path] = sorted({n for n, _ in gone if not n.lower().endswith("_shine")})
    writing = {tex.lower() for _, tex in sprites}
    still_used = set()
    for path in gfx_files(world):
        text = own_text if path == own_file else other_text.get(path, world.docs.text(path))
        still_used |= {m.lower() for m in re.findall(r'(?:texturefile|animationmaskfile)\s*=\s*"([^"]+)"', text)}
    deletes = sorted({tex for _, tex in removed
                      if tex and tex.lower() not in writing and tex.lower() not in still_used
                      and world.docs.binary(tex) is not None})
    replaced = sorted({n for n, _ in removed if not n.lower().endswith("_shine") and n.lower() in keep_lower})
    return {"own_text": own_text, "other_text": other_text, "deletes": deletes, "replaced": replaced,
            "elsewhere": elsewhere, "stale": sorted({n for n in stale if not n.lower().endswith("_shine")})}


# ================================================================ assigning icons
ASSIGN_KEY = {"focus": "icon", "idea": "picture", "decision": "icon", "decision_category": "icon"}
ASSIGN_FILES = {"focus": "common/national_focus", "idea": "common/ideas", "decision": "common/decisions",
                "decision_category": "common/decisions/categories", "tech": "common/technologies"}
ASSIGN_THING = {"focus": "focus", "idea": "national spirit", "decision": "decision",
                "decision_category": "decision category", "tech": "technology"}
# Types applied to a thing by naming the sprite after it (no script key is rewritten).
NAMED_TARGETS = {"tech"}


@dataclass(frozen=True)
class Target:
    """A focus / idea / decision / decision category the icon can be assigned to."""
    code: str
    path: str               # script file, relative to the mod root
    current: str            # its present icon/picture value ("" if none)


def _target_nodes(text: str, kind: str):
    """(code, block node) of every thing of the kind in one script file."""
    nodes = parse(text)
    if kind == "focus":
        for top in nodes:
            if top.children is None:
                continue
            inner = top.children if top.key == "focus_tree" else [top]
            for n in inner:
                if n.key in ("focus", "shared_focus", "joint_focus") and n.children is not None:
                    code = scalar(text, n.children, "id")
                    if code:
                        yield code, n
    elif kind == "idea":
        for top in nodes:
            if top.key != "ideas" or top.children is None:
                continue
            for category in top.children:
                for n in category.children or []:
                    if n.children is not None:
                        yield n.key, n
    elif kind == "tech":
        for top in nodes:
            if top.key != "technologies" or top.children is None:
                continue
            for n in top.children:
                if n.children is not None and not n.key.startswith("@"):
                    yield n.key, n
    elif kind == "decision":
        for category in nodes:
            for n in category.children or []:
                if n.children is not None:
                    yield n.key, n
    else:
        for n in nodes:
            if n.children is not None:
                yield n.key, n


def target_files(world, kind: str) -> list[str]:
    folder = ASSIGN_FILES[kind]
    found = {f"{folder}/{p.name}" for p in (world.root / folder).glob("*.txt")}
    found |= {p for p in world.docs.drafts if p.startswith(folder + "/") and p.count("/") == folder.count("/") + 1
              and p.endswith(".txt") and world.docs.drafts[p] is not None}
    return sorted(found, key=str.casefold)


def assignment_targets(world, kind: str) -> list[Target]:
    """Every thing of the kind in the mod's script (drafts included), in file order.
    For technologies `current` is the texture of its GFX_<tech>_medium sprite in the mod."""
    if kind in NAMED_TARGETS:
        sprites = sprite_textures(world)
        out = []
        for path in target_files(world, kind):
            try:
                found = list(_target_nodes(world.docs.text(path), kind))
            except ValueError:
                continue
            for code, _ in found:
                hit = sprites.get(sprite_name(code, kind).lower()) if NAME_PATTERN.fullmatch(code) else None
                out.append(Target(code, path, hit[1] if hit else ""))
        return out
    key = ASSIGN_KEY[kind]
    out = []
    for path in target_files(world, kind):
        text = world.docs.text(path)
        try:
            found = list(_target_nodes(text, kind))
        except ValueError:
            continue                                 # a file the parser cannot read is skipped
        for code, node in found:
            current = [c for c in node.children if c.key == key]
            out.append(Target(code, path, value(text, current[0]).strip('"') if current
                              and current[0].children is None else ("(dynamic)" if current else "")))
    return out


def assigned_value(sprite: str, kind: str) -> str:
    """What the script writes: focuses name the sprite; ideas and decisions drop GFX_idea_ etc."""
    prefix = icon_type(kind).prefix
    return sprite[len(prefix):] if prefix and sprite.startswith(prefix) else sprite


def _line_bounds(text: str, start: int, end: int):
    """Span to delete for a node: its whole line(s) when nothing else is on them."""
    ls = text.rfind("\n", 0, start) + 1
    le = text.find("\n", end)
    le = len(text) if le < 0 else le
    rest = text[end:le]
    if not text[ls:start].strip() and (not rest.strip() or rest.strip().startswith("#")):
        return ls, (le + 1 if le < len(text) else le)
    stop = end
    while stop < len(text) and text[stop] in " \t":
        stop += 1
    return start, stop


def set_assignment(text: str, node, key: str, new_value: str) -> str:
    """Point one block's key (icon / picture) at new_value: the first existing assignment is
    rewritten (a dynamic { } form becomes a plain one), any further ones are removed, and a
    missing one is added (after id = for focuses, else at the top of the block)."""
    existing = [c for c in node.children if c.key == key]
    if existing:
        first, rest = existing[0], existing[1:]
        for c in reversed(rest):
            a, b = _line_bounds(text, c.start, c.end)
            text = text[:a] + text[b:]
        if first.children is None:
            return text[:first.value_start] + new_value + text[first.end:]
        return text[:first.start] + f"{key} = {new_value}" + text[first.end:]
    nl = "\r\n" if "\r\n" in text else "\n"
    open_brace = node.value_start
    if "\n" not in text[open_brace:node.end]:                # one-line block: key = { a = b }
        return text[:open_brace + 1] + f" {key} = {new_value}" + text[open_brace + 1:]
    anchor = next((c for c in node.children if c.key == "id"), None)
    if node.children:
        first = node.children[0]
        ls = text.rfind("\n", 0, first.start) + 1
        indent = text[ls:first.start] if not text[ls:first.start].strip() else "\t"
    else:
        ls = text.rfind("\n", 0, node.start) + 1
        indent = re.match(r"[ \t]*", text[ls:]).group() + "\t"
    pos = anchor.end if anchor else open_brace + 1
    le = text.find("\n", pos)
    le = len(text) if le < 0 else le
    if le > 0 and text[le - 1] == "\r":
        le -= 1
    return text[:le] + nl + indent + f"{key} = {new_value}" + text[le:]


def assign_icon(world, kind: str, code: str, sprite: str) -> tuple[str, str, str]:
    """(script path, new text, old value) assigning the sprite to the thing with this code.
    Only the assignment changes; old sprites and icon files are left alone."""
    key = ASSIGN_KEY[kind]
    for path in target_files(world, kind):
        text = world.docs.text(path)
        try:
            found = dict(_target_nodes(text, kind))
        except ValueError:
            continue
        if code in found:
            node = found[code]
            current = [c for c in node.children if c.key == key]
            old = (value(text, current[0]).strip('"') if current[0].children is None else "(dynamic)") if current else ""
            new = set_assignment(text, node, key, assigned_value(sprite, kind))
            parse(new)
            return path, new, old
    raise ValueError(f"No {ASSIGN_THING[kind]} named {code} in {ASSIGN_FILES[kind]}/")


# ================================================================ setups
def _copy_asset(path: str, folder: Path, cache: dict) -> str:
    if not path:
        return ""
    src = Path(path)
    if not src.is_file():
        raise ValueError(f"Missing file: {path}")
    if str(src) not in cache:
        digest = hashlib.sha1(src.read_bytes()).hexdigest()[:8]
        stem = re.sub(r"(_[0-9a-f]{8})+$", "", src.stem)        # do not stack hashes on re-save
        target = folder / "assets" / f"{stem}_{digest}{src.suffix}"
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(src, target)
        cache[str(src)] = target.relative_to(folder).as_posix()
    return cache[str(src)]


def save_setup(comp: Composition, name: str) -> Path:
    folder = SETUP_DIR / check_name(name)
    folder.mkdir(parents=True, exist_ok=True)
    cache = {}
    data = comp.to_dict()
    for key in ("background", "grime_texture", "shading_texture"):
        data[key] = _copy_asset(data[key], folder, cache)
    for layer in data["layers"]:
        if layer["kind"] == "image":
            layer["image"] = _copy_asset(layer["image"], folder, cache)
    (folder / "setup.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
    return folder


def load_setup(folder: Path) -> Composition:
    folder = Path(folder)
    data = json.loads((folder / "setup.json").read_text(encoding="utf-8"))
    if data.get("version", 1) > SETUP_VERSION:
        raise ValueError("This setup was saved by a newer painter")
    for key in ("background", "grime_texture", "shading_texture"):
        if data.get(key):
            data[key] = str(folder / data[key])
    for layer in data.get("layers", []):
        if layer.get("kind") == "image" and layer.get("image"):
            layer["image"] = str(folder / layer["image"])
    return Composition.from_dict(data)


def setup_names(kind: str | None = None) -> list[str]:
    """Saved setups; with kind, only those made for that icon type (old setups: focus)."""
    out = []
    for path in SETUP_DIR.glob("*/setup.json"):
        if kind is not None:
            try:
                made_for = json.loads(path.read_text(encoding="utf-8")).get("icon_type", "focus")
            except (OSError, ValueError):
                continue
            if made_for != kind:
                continue
        out.append(path.parent.name)
    return sorted(out)


# ================================================================ saved shapes
def save_shape(layer: Layer, name: str) -> Path:
    """Store a shape layer (territory, fill, outline, placement...) for reuse."""
    if layer.kind != "shape":
        raise ValueError("Only country shape layers can be saved as shapes.")
    SAVED_SHAPE_DIR.mkdir(parents=True, exist_ok=True)
    path = SAVED_SHAPE_DIR / f"{check_name(name)}.json"
    data = asdict(layer)
    data["name"] = name
    data["version"] = SETUP_VERSION
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return path


def load_shape(name: str) -> Layer:
    data = json.loads((SAVED_SHAPE_DIR / f"{check_name(name)}.json").read_text(encoding="utf-8"))
    return layer_from_dict(data)


def saved_shape_names() -> list[str]:
    return sorted(p.stem for p in SAVED_SHAPE_DIR.glob("*.json"))



# ================================================================ asset library
_digests: dict = {}


def pixel_digest(path) -> str:
    """Hash of the decoded pixels, so the same picture in another file or format matches."""
    path = Path(path)
    key = (str(path), path.stat().st_mtime, path.stat().st_size)
    if key not in _digests:
        img = open_image(path)
        _digests[key] = hashlib.sha1(repr(img.size).encode() + img.tobytes()).hexdigest()
    return _digests[key]


def library_kinds() -> list[str]:
    """Every library: the sub-folders of LIBRARY_DIR (add, rename or fill them by hand);
    the built-in ones are created if missing."""
    for kind in LIBRARY_KINDS:
        (LIBRARY_DIR / kind).mkdir(parents=True, exist_ok=True)
    return sorted((p.name for p in LIBRARY_DIR.iterdir() if p.is_dir() and not p.name.startswith(".")),
                  key=str.casefold)


def new_library(name: str) -> str:
    """Create a library folder; returns its name."""
    kind = library_name(name)
    if kind.casefold() in {k.casefold() for k in library_kinds()}:
        raise FileExistsError(f"There already is a library called '{kind}'.")
    (LIBRARY_DIR / kind).mkdir(parents=True)
    return kind


def library_entries(kind: str) -> list[tuple[str, Path]]:
    """(name, file) of every picture in a library folder (any readable image type)."""
    folder = LIBRARY_DIR / kind
    if not folder.is_dir():
        return []
    return sorted(((p.stem, p) for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_TYPES),
                  key=lambda e: e[0].casefold())


def library_duplicate(path) -> Path | None:
    """The library file (any kind) showing the same pixels as `path`, if there is one."""
    wanted = pixel_digest(path)
    for kind in library_kinds():
        for _, entry in library_entries(kind):
            try:
                if pixel_digest(entry) == wanted:
                    return entry
            except (OSError, ValueError):
                continue
    return None


def library_name(name: str) -> str:
    name = re.sub(r"[^\w\s()&'+.-]", "", name).strip().strip(".")
    if not name:
        raise ValueError("Give the picture a name.")
    return name


def library_add(kind: str, source, name: str, replace: bool = False) -> Path:
    if kind not in library_kinds():
        raise ValueError(f"There is no library called '{kind}'.")
    target = LIBRARY_DIR / kind / f"{library_name(name)}.png"
    if target.exists() and not replace:
        raise FileExistsError(f"'{target.stem}' already exists in the {kind} library.")
    target.parent.mkdir(parents=True, exist_ok=True)
    open_image(source).save(target)
    return target


def library_seed_from_setups() -> list[Path]:
    """Add every background/image used by saved setups to the library (once per picture)."""
    added = []
    for setup in sorted(SETUP_DIR.glob("*/setup.json")):
        try:
            data = json.loads(setup.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        used = [("backgrounds", data.get("background", ""))]
        used += [("images", l.get("image", "")) for l in data.get("layers", []) if l.get("kind") == "image"]
        for kind, rel in used:
            src = setup.parent / rel if rel else None
            if not src or not src.is_file():
                continue
            try:
                if library_duplicate(src) is not None:
                    continue
                name = re.sub(r"(_[0-9a-f]{8})+$", "", src.stem)
                n, base = 2, name
                while (LIBRARY_DIR / kind / f"{name}.png").exists():
                    name, n = f"{base} {n}", n + 1
                added.append(library_add(kind, src, name))
            except (OSError, ValueError):
                continue
    return added


# ================================================================ layer masks
# A fixed mask is stored at SS x the icon size and stays put on the background. A relative
# mask is stored in the layer's own frame: its unrotated box (geometry width x height) plus
# MASK_MARGIN of that box on each side, so it moves, resizes, turns and mirrors with the
# layer. `geo` below is Renderer.geometry(layer): (centre x, centre y, width, height, angle).
MASK_MARGIN = 0.25
MASK_MAX_SIDE = 1024            # relative masks are at most this many pixels on a side
_masks: dict = {}


def _remember_mask(key, value):
    if len(_masks) > 32:
        _masks.pop(next(iter(_masks)))
    _masks[key] = value
    return value


def _decoded(mask: str) -> np.ndarray:
    key = ("decoded", hashlib.sha1(mask.encode()).hexdigest())
    if key not in _masks:
        img = Image.open(io.BytesIO(base64.b64decode(mask))).convert("L")
        _remember_mask(key, np.asarray(img).astype(np.float32) / 255)
    return _masks[key]


def mask_array(layer: Layer, canvas: tuple[int, int]) -> np.ndarray:
    """A fixed mask as float 0..1 at SS x canvas size (zeros when there is none)."""
    shape = (canvas[0] * SS, canvas[1] * SS)
    if not layer.mask:
        return np.zeros(shape, np.float32)
    key = (hashlib.sha1(layer.mask.encode()).hexdigest(), shape)
    if key not in _masks:
        img = Image.open(io.BytesIO(base64.b64decode(layer.mask))).convert("L")
        if img.size != (shape[1], shape[0]):
            img = img.resize((shape[1], shape[0]), Image.NEAREST)
        _remember_mask(key, np.asarray(img).astype(np.float32) / 255)
    return _masks[key]


def relative_mask_size(geo) -> tuple[int, int]:
    """(width, height) in pixels of a new relative mask for a layer of this geometry."""
    span = 1 + 2 * MASK_MARGIN
    w, h = max(geo[2], 1) * SS * span, max(geo[3], 1) * SS * span
    k = min(1.0, MASK_MAX_SIDE / max(w, h))
    return max(8, round(w * k)), max(8, round(h * k))


def _local_matrix(layer: Layer, geo, size: tuple[int, int]) -> np.ndarray:
    """3x3 map from relative-mask pixels (x, y, 1) to supersampled icon pixels."""
    cx, cy, w, h, angle = geo
    span = 1 + 2 * MASK_MARGIN
    w, h = max(w, 1), max(h, 1)
    to_box = np.array([[w * span / size[0], 0, -w * span / 2], [0, h * span / size[1], -h * span / 2], [0, 0, 1]])
    flip = np.diag([-1.0 if layer.mirror else 1.0, 1.0, 1.0])
    slant = np.array([[1, layer.skew, 0], [0, 1, 0], [0, 0, 1]])
    t = np.radians(angle)                       # counter-clockwise on screen, like rotate_rgba
    turn = np.array([[np.cos(t), np.sin(t), 0], [-np.sin(t), np.cos(t), 0], [0, 0, 1]])
    place = np.array([[SS, 0, SS * cx], [0, SS, SS * cy], [0, 0, 1]])
    return place @ turn @ slant @ flip @ to_box


def _warp(src: np.ndarray, shape: tuple[int, int], out_to_src: np.ndarray) -> np.ndarray:
    """Resample src into an array of `shape` (rows, cols); out_to_src maps output pixels to
    source pixels. Outside the source is 0 (nothing hidden)."""
    m = out_to_src
    img = Image.fromarray(src.astype(np.float32), "F")
    out = img.transform((shape[1], shape[0]), Image.AFFINE, (m[0, 0], m[0, 1], m[0, 2], m[1, 0], m[1, 1], m[1, 2]),
                        resample=Image.BILINEAR)
    return np.asarray(out).clip(0, 1).astype(np.float32)


def _need_geo(geo):
    if geo is None:
        raise ValueError("A mask that follows the layer needs the layer's position and size.")


def canvas_mask(layer: Layer, canvas: tuple[int, int], geo=None) -> np.ndarray:
    """The layer's mask on the icon, float 0..1 at SS x canvas size, in either mode."""
    if not layer.mask or not layer.mask_relative:
        return mask_array(layer, canvas)
    _need_geo(geo)
    shape = (canvas[0] * SS, canvas[1] * SS)
    key = ("placed", hashlib.sha1(layer.mask.encode()).hexdigest(), shape,
           tuple(round(float(v), 4) for v in geo), layer.mirror, layer.skew)
    if key not in _masks:
        local = _decoded(layer.mask)
        matrix = _local_matrix(layer, geo, (local.shape[1], local.shape[0]))
        _remember_mask(key, _warp(local, shape, np.linalg.inv(matrix)))
    return _masks[key]


def encode_mask(mask: np.ndarray) -> str:
    if not mask.any():
        return ""
    buf = io.BytesIO()
    Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8), "L").save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _stamp(mask: np.ndarray, points, r: float, hide: bool, to_icon: np.ndarray | None = None) -> None:
    """Round brush dabs (mask pixel coordinates, radius in mask pixels), in place. With to_icon
    (2x2, mask to supersampled icon pixels) the radius is in icon pixels and the dab is round on
    the icon, whatever the layer's stretch and skew."""
    h, w = mask.shape
    rx = ry = r
    if to_icon is not None:
        back = np.linalg.inv(to_icon)
        rx, ry = r * np.hypot(*back[0]), r * np.hypot(*back[1])
    for cx, cy in points:
        x0, x1 = max(int(cx - rx) - 1, 0), min(int(cx + rx) + 2, w)
        y0, y1 = max(int(cy - ry) - 1, 0), min(int(cy + ry) + 2, h)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.ogrid[y0:y1, x0:x1]
        dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
        if to_icon is not None:
            dx, dy = to_icon[0, 0] * dx + to_icon[0, 1] * dy, to_icon[1, 0] * dx + to_icon[1, 1] * dy
        brush = np.clip(r + 0.5 - np.hypot(dx, dy), 0, 1)
        sub = mask[y0:y1, x0:x1]
        mask[y0:y1, x0:x1] = np.maximum(sub, brush) if hide else np.minimum(sub, 1 - brush)


def paint_mask(layer: Layer, canvas: tuple[int, int], x: float, y: float, radius: float, hide: bool = True,
               previous: tuple[float, float] | None = None, geo=None) -> None:
    """Paint (hide) or erase (reveal) a round brush stroke at icon coordinates."""
    pts = [(x, y)]
    if previous is not None:            # fill the gap between two mouse positions
        steps = max(1, int(np.hypot(x - previous[0], y - previous[1]) / max(radius / 2, 0.25)))
        pts = [(previous[0] + (x - previous[0]) * i / steps, previous[1] + (y - previous[1]) * i / steps)
               for i in range(1, steps + 1)]
    if not layer.mask_relative:
        mask = mask_array(layer, canvas).copy()
        _stamp(mask, [(px * SS, py * SS) for px, py in pts], radius * SS, hide)
        layer.mask = encode_mask(mask)
        return
    _need_geo(geo)
    if layer.mask:
        mask = _decoded(layer.mask).copy()
    else:
        w, h = relative_mask_size(geo)
        mask = np.zeros((h, w), np.float32)
    matrix = _local_matrix(layer, geo, (mask.shape[1], mask.shape[0]))
    inverse = np.linalg.inv(matrix)
    local = [tuple((inverse @ (px * SS, py * SS, 1.0))[:2]) for px, py in pts]
    if reshaped(layer):
        _stamp(mask, local, radius * SS, hide, matrix[:2, :2])
    else:
        _stamp(mask, local, radius * SS * float(np.hypot(inverse[0, 0], inverse[1, 0])), hide)
    layer.mask = encode_mask(mask)


def invert_mask(layer: Layer, canvas: tuple[int, int], geo=None) -> None:
    """Hide what was shown and show what was hidden (a relative mask: within its frame)."""
    if not layer.mask_relative:
        layer.mask = encode_mask(1 - mask_array(layer, canvas))
        return
    if layer.mask:
        mask = _decoded(layer.mask)
    else:
        _need_geo(geo)
        w, h = relative_mask_size(geo)
        mask = np.zeros((h, w), np.float32)
    layer.mask = encode_mask(1 - mask)


def set_mask_relative(layer: Layer, relative: bool, canvas: tuple[int, int], geo=None) -> None:
    """Switch between a mask that follows the layer and one fixed to the background,
    keeping what is hidden right now where it is."""
    if relative == layer.mask_relative:
        return
    if layer.mask:
        _need_geo(geo)
        if relative:
            w, h = relative_mask_size(geo)
            new = _warp(mask_array(layer, canvas), (h, w), _local_matrix(layer, geo, (w, h)))
        else:
            new = canvas_mask(layer, canvas, geo)
        layer.mask = encode_mask(new)
    layer.mask_relative = relative


def mask_levels(layer: Layer, canvas: tuple[int, int], geo=None) -> tuple[np.ndarray, np.ndarray]:
    """(supersampled, icon-size) hide amounts, soft or sharp as the layer asks (cached)."""
    key = ("levels", hashlib.sha1(layer.mask.encode()).hexdigest(), canvas, layer.mask_soft, layer.mask_relative,
           tuple(round(float(v), 4) for v in geo) if geo is not None and layer.mask_relative else None,
           (layer.mirror, layer.skew) if layer.mask_relative else None)
    if key not in _masks:
        _remember_mask(key, _mask_levels(layer, canvas, geo))
    return _masks[key]


def _mask_levels(layer: Layer, canvas: tuple[int, int], geo=None) -> tuple[np.ndarray, np.ndarray]:
    big = canvas_mask(layer, canvas, geo)
    if layer.mask_soft:
        big = np.clip(blur(big, 0.6 * SS), 0, 1)
        small = big.reshape(canvas[0], SS, canvas[1], SS).mean((1, 3))
    else:
        small = (big.reshape(canvas[0], SS, canvas[1], SS).mean((1, 3)) >= 0.5).astype(np.float32)
        big = np.repeat(np.repeat(small, SS, 0), SS, 1)
    return big, small


# ================================================================ moving and resizing layers
def turn_matrix(angle: float) -> np.ndarray:
    """2x2 counter-clockwise turn on screen (y down)."""
    t = np.radians(angle)
    return np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])


def frame_matrix(layer: Layer, geo) -> np.ndarray:
    """2x2 map from offsets inside the layer's upright box to offsets on the icon."""
    return turn_matrix(geo[4]) @ np.array([[1.0, layer.skew], [0.0, 1.0]])


def layer_corners(layer: Layer, geo) -> np.ndarray:
    """The four corners of a layer's box on the icon (from the top left, clockwise)."""
    cx, cy, w, h, _ = geo
    box = np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])
    return box @ frame_matrix(layer, geo).T + (cx, cy)


def place_centre(layer: Layer, cx: float, cy: float, geometry) -> None:
    """Move a layer so that its centre is at (cx, cy)."""
    if layer.kind != "shape":
        _, _, w, h, _ = geometry(layer)
        cx, cy = cx - w / 2, cy - h / 2
    layer.x, layer.y = round(float(cx), 3), round(float(cy), 3)


def transform_layer(layer: Layer, start: Layer, start_geo, matrix: np.ndarray, about, geometry,
                    uniform: float = 1.0) -> None:
    """Set `layer` to `start` moved through the 2x2 matrix about a point, so a group keeps its
    arrangement. `uniform` is the resize factor in the matrix that applies to both axes: it goes
    into the scale and also resizes outline and cast shadow. The rest becomes angle, stretch and
    skew, so rotated members of a stretched group stay exact."""
    base = "radius" if start.kind == "shape" else "scale"
    turn = "rotation" if start.kind == "shape" else "angle"
    setattr(layer, base, round(getattr(start, base) * uniform, 4))
    for name in ("outline_width", "shadow_x", "shadow_y", "shadow_blur"):
        setattr(layer, name, round(getattr(start, name) * uniform, 4))
    rest = np.asarray(matrix, float) / uniform
    if not np.allclose(rest, np.eye(2)):
        full = rest @ frame_matrix(start, start_geo) @ np.diag([start.stretch_x, start.stretch_y])
        a, c = full[:, 0]
        angle = float(np.degrees(np.arctan2(-c, a)))
        upright = turn_matrix(angle).T @ full
        setattr(layer, turn, round((angle + 180) % 360 - 180, 3))
        layer.stretch_x, layer.stretch_y = round(float(upright[0, 0]), 4), round(float(upright[1, 1]), 4)
        layer.skew = round(float(upright[0, 1] / upright[1, 1]), 4) + 0.0
    centre = np.asarray(about) + np.asarray(matrix) @ (np.array(start_geo[:2]) - about)
    place_centre(layer, *centre, geometry)


def add_stroke(layer: Layer, points, canvas: tuple[int, int], geometry) -> None:
    """Add a line (icon coordinates) with the layer's pen; earlier lines and the mask stay put.
    canvas is (height, width)."""
    if not points:
        return
    if not layer.strokes:                       # nothing to keep: the layer starts out as the icon itself
        layer.x = layer.y = layer.angle = layer.skew = 0.0
        layer.scale = layer.stretch_x = layer.stretch_y = 1.0
        layer.mirror, layer.mask = False, ""
        local, width = np.array(points, float), layer.line_width
    else:
        inverse = np.linalg.inv(_stroke_matrix(layer, geometry(layer)))
        local = np.array(points, float) @ inverse[:2, :2].T + inverse[:2, 2]
        width = layer.line_width / (layer.scale * float(np.sqrt(layer.stretch_x * layer.stretch_y)))
    stroke = {"points": [[round(float(x), 2), round(float(y), 2)] for x, y in local],
              "width": round(width, 3), "color": layer.color}
    _set_strokes(layer, layer.strokes + [stroke], canvas, geometry)


def remove_stroke(layer: Layer, x: float, y: float, reach: float, canvas: tuple[int, int], geometry) -> bool:
    """Remove the topmost line within `reach` icon pixels of an icon point."""
    if not layer.strokes:
        return False
    matrix = _stroke_matrix(layer, geometry(layer))
    zoom = layer.scale * float(np.sqrt(layer.stretch_x * layer.stretch_y))
    for index in reversed(range(len(layer.strokes))):
        stroke = layer.strokes[index]
        pts = np.array(stroke["points"], float) @ matrix[:2, :2].T + matrix[:2, 2]
        if layer_art.distance((x, y), pts) <= stroke["width"] * zoom / 2 + reach:
            _set_strokes(layer, layer.strokes[:index] + layer.strokes[index + 1:], canvas, geometry)
            return True
    return False


def restyle_strokes(layer: Layer, canvas: tuple[int, int], geometry) -> None:
    """Give every line the layer's current pen colour and width."""
    if layer.strokes:
        width = layer.line_width / (layer.scale * float(np.sqrt(layer.stretch_x * layer.stretch_y)))
        _set_strokes(layer, [{**s, "width": round(width, 3), "color": layer.color} for s in layer.strokes],
                     canvas, geometry)


def _stroke_matrix(layer: Layer, geo) -> np.ndarray:
    """3x3 map from a draw layer's own coordinates to icon pixels."""
    x0, y0, x1, y1 = layer_art.stroke_box(layer.strokes)
    cx, cy, w, h, _ = geo
    size = np.array([[(-1 if layer.mirror else 1) * w / (x1 - x0), 0], [0, h / (y1 - y0)]])
    out = np.eye(3)
    out[:2, :2] = frame_matrix(layer, geo) @ size
    out[:2, 2] = (cx, cy) - out[:2, :2] @ ((x0 + x1) / 2, (y0 + y1) / 2)
    return out


def _set_strokes(layer: Layer, strokes: list, canvas, geometry) -> None:
    follows = bool(layer.mask) and layer.mask_relative and bool(strokes)
    if follows:                                 # the box changes: hold the mask on the icon meanwhile
        set_mask_relative(layer, False, canvas, geometry(layer))
    matrix = _stroke_matrix(layer, geometry(layer)) if layer.strokes else np.eye(3)
    layer.strokes = strokes
    if strokes:
        x0, y0, x1, y1 = layer_art.stroke_box(strokes)
        place_centre(layer, *(matrix @ ((x0 + x1) / 2, (y0 + y1) / 2, 1))[:2], geometry)
    if follows:
        set_mask_relative(layer, True, canvas, geometry(layer))
