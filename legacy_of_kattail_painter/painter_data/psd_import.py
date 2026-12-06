"""Minimal PSD reader for importing flag templates into the Focus Icon Generator.

Reads what the two flag templates use: 8-bit RGB layers (raw or RLE channels),
blend mode, opacity, clipping, names, and the placed-layer (smart object)
descriptor with its corner transform, custom warp mesh and embedded source file.
Anything else in the file is skipped.

Run from the mod root to (re)import the bundled templates:
    python -B legacy_of_kattail_painter/painter_data/psd_import.py "<Focus & National Spirits Pieces folder>"
"""
from __future__ import annotations

import io
import json
import struct
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


class Reader:
    def __init__(self, data: bytes, pos: int = 0):
        self.data, self.pos = data, pos

    def take(self, n: int) -> bytes:
        out = self.data[self.pos:self.pos + n]
        if len(out) != n:
            raise ValueError("Unexpected end of PSD data")
        self.pos += n
        return out

    def u8(self): return self.take(1)[0]
    def u16(self): return struct.unpack(">H", self.take(2))[0]
    def i16(self): return struct.unpack(">h", self.take(2))[0]
    def u32(self): return struct.unpack(">I", self.take(4))[0]
    def i32(self): return struct.unpack(">i", self.take(4))[0]
    def u64(self): return struct.unpack(">Q", self.take(8))[0]
    def f64(self): return struct.unpack(">d", self.take(8))[0]

    def unicode(self) -> str:
        n = self.u32()
        return self.take(2 * n).decode("utf-16-be").rstrip("\x00")

    def key(self) -> str:
        n = self.u32()
        return self.take(n if n else 4).decode("latin-1")


# ---------------------------------------------------------------- descriptors
def read_descriptor(r: Reader) -> dict:
    r.unicode()          # class name
    r.key()              # class id
    out = {}
    for _ in range(r.u32()):
        key = r.key()
        out[key.strip()] = read_item(r, r.take(4).decode("latin-1"))
    return out


def read_item(r: Reader, kind: str):
    if kind in ("Objc", "GlbO"):
        return read_descriptor(r)
    if kind == "VlLs":
        return [read_item(r, r.take(4).decode("latin-1")) for _ in range(r.u32())]
    if kind == "doub":
        return r.f64()
    if kind == "UntF":
        r.take(4)
        return r.f64()
    if kind == "UnFl":
        r.take(4)
        return [r.f64() for _ in range(r.u32())]
    if kind == "long":
        return r.i32()
    if kind == "comp":
        return r.u64()
    if kind == "bool":
        return bool(r.u8())
    if kind == "enum":
        r.key()
        return r.key()
    if kind == "type" or kind == "GlbC":
        r.unicode()
        return r.key()
    if kind == "TEXT":
        return r.unicode()
    if kind in ("tdta", "Pth "):
        return r.take(r.u32())
    if kind == "ObAr":
        r.u32()  # version
        return read_descriptor(r)
    if kind == "obj ":
        out = []
        for _ in range(r.u32()):
            ref = r.take(4).decode("latin-1")
            if ref in ("prop", "Clss", "Enmr", "rele", "name"):
                r.unicode()
                r.key()
            if ref == "prop":
                out.append(r.key())
            elif ref == "Enmr":
                r.key()
                out.append(r.key())
            elif ref == "rele" or ref in ("Idnt", "indx"):
                out.append(r.i32())
            elif ref == "name":
                out.append(r.unicode())
        return out
    raise ValueError(f"Unsupported descriptor item {kind!r}")


# ---------------------------------------------------------------- layers
@dataclass
class Layer:
    name: str
    box: tuple[int, int, int, int]          # left, top, right, bottom
    blend: str
    opacity: float
    clipped: bool
    hidden: bool
    channels: list[tuple[int, int]]
    blocks: dict = field(default_factory=dict)
    image: Image.Image | None = None        # RGBA, size of `box`

    @property
    def placed(self) -> dict | None:
        """The smart-object descriptor (SoLd), if this is a placed layer."""
        blob = self.blocks.get("SoLd")
        if blob is None:
            return None
        r = Reader(blob)
        r.take(4)   # 'soLD'
        r.u32()     # version
        r.u32()     # descriptor version
        return read_descriptor(r)


@dataclass
class Psd:
    width: int
    height: int
    layers: list[Layer]             # bottom to top
    linked_files: list[bytes]


def _channel(r: Reader, width: int, height: int, length: int) -> np.ndarray:
    end = r.pos + length
    compression = r.u16()
    if width == 0 or height == 0:
        r.pos = end
        return np.zeros((height, width), np.uint8)
    if compression == 0:
        out = np.frombuffer(r.take(width * height), np.uint8).reshape(height, width)
    elif compression == 1:
        counts = [r.u16() for _ in range(height)]
        rows = []
        for count in counts:
            rows.append(_unpack_bits(r.take(count), width))
        out = np.array(rows, np.uint8)
    else:
        raise ValueError("Only raw and RLE PSD channels are supported")
    r.pos = end
    return out


def _unpack_bits(data: bytes, width: int) -> list[int]:
    out, i = [], 0
    while i < len(data) and len(out) < width:
        n = data[i]
        i += 1
        if n < 128:
            out.extend(data[i:i + n + 1])
            i += n + 1
        elif n > 128:
            out.extend([data[i]] * (257 - n))
            i += 1
    return (out + [0] * width)[:width]


def read_psd(path: Path) -> Psd:
    data = Path(path).read_bytes()
    r = Reader(data)
    if r.take(4) != b"8BPS" or r.u16() != 1:
        raise ValueError(f"{path} is not a PSD file")
    r.take(6)
    r.u16()                     # channel count
    height, width = r.u32(), r.u32()
    if r.u16() != 8:
        raise ValueError("Only 8-bit PSD files are supported")
    r.u16()                     # colour mode
    r.take(r.u32())             # colour mode data
    r.take(r.u32())             # image resources
    layer_mask_end = r.u32() + r.pos
    info_end = r.u32() + r.pos
    count = abs(r.i16())
    layers = []
    for _ in range(count):
        top, left, bottom, right = r.i32(), r.i32(), r.i32(), r.i32()
        channels = [(r.i16(), r.u32()) for _ in range(r.u16())]
        if r.take(4) != b"8BIM":
            raise ValueError("Bad layer blend signature")
        blend = r.take(4).decode("latin-1")
        opacity, clipping, flags = r.u8() / 255, r.u8(), r.u8()
        r.u8()
        extra_end = r.u32() + r.pos
        r.take(r.u32())         # layer mask
        r.take(r.u32())         # blending ranges
        n = r.u8()
        name = r.take(n).decode("latin-1")
        r.take((4 - (n + 1) % 4) % 4)
        blocks = {}
        while r.pos + 12 <= extra_end:
            if r.take(4) not in (b"8BIM", b"8B64"):
                break
            key = r.take(4).decode("latin-1")
            size = r.u32()
            blocks[key] = r.take(size)
            r.take(size % 2) if False else None
        r.pos = extra_end
        if "luni" in blocks:
            name = Reader(blocks["luni"]).unicode()
        layers.append(Layer(name, (left, top, right, bottom), blend, opacity, bool(clipping),
                            bool(flags & 2), channels, blocks))
    for layer in layers:
        left, top, right, bottom = layer.box
        w, h = max(0, right - left), max(0, bottom - top)
        planes = {}
        for cid, length in layer.channels:
            planes[cid] = _channel(r, w, h, length)
        if w and h and all(c in planes for c in (0, 1, 2)):
            alpha = planes.get(-1, np.full((h, w), 255, np.uint8))
            layer.image = Image.fromarray(np.dstack([planes[0], planes[1], planes[2], alpha]), "RGBA")
    r.pos = info_end
    r.take(r.u32())             # global layer mask info
    linked = []
    # global additional layer info holds embedded smart-object files (lnk2 / lnk3 / lnkD)
    while r.pos + 12 <= layer_mask_end:
        if r.take(4) not in (b"8BIM", b"8B64"):
            break
        key = r.take(4).decode("latin-1")
        size = r.u32()
        block = r.take(size)
        if key in ("lnk2", "lnk3", "lnkD"):
            linked += _linked_files(block)
        r.pos += (4 - size % 4) % 4
    return Psd(width, height, layers, linked)


def _linked_files(block: bytes) -> list[bytes]:
    out, r = [], Reader(block)
    while r.pos + 8 < len(block):
        start = r.pos
        length = r.u64()
        end = start + 8 + length
        if r.take(4) != b"liFD":
            break
        r.u32()                         # version
        r.take(r.u8())                  # unique id (pascal)
        r.unicode()                     # original file name
        r.take(8)                       # file type, creator
        size = r.u64()
        if r.u8():                      # open-file descriptor present
            r.u32()
            read_descriptor(r)
        out.append(r.take(size))
        r.pos = end + (4 - (end % 4)) % 4 if (end % 4) else end
    return out


# ---------------------------------------------------------------- template import
def placed_mapping(layer: Layer) -> dict:
    """Mapping of a placed layer: its source size, corner quad and optional warp mesh."""
    desc = layer.placed or {}
    quad = desc.get("nonAffineTransform") or desc.get("Trnf")
    size = desc.get("Sz", {})
    warp = desc.get("warp", {})
    bounds = warp.get("bounds", {})
    w = size.get("Wdth") or bounds.get("Rght")
    h = size.get("Hght") or bounds.get("Btom")
    mapping = {"source_size": [w, h], "quad": [[quad[i], quad[i + 1]] for i in range(0, 8, 2)]}
    custom = warp.get("customEnvelopeWarp")
    if warp.get("warpStyle") == "warpCustom" and custom:
        points = custom["meshPoints"]
        mapping["kind"] = "mesh"
        mapping["mesh"] = [[x, y] for x, y in zip(points["Hrzn"], points["Vrtc"])]
    else:
        mapping["kind"] = "quad"
    for fx in (desc.get("filterFX") or {}).get("filterFXList", []):
        shapes = (fx.get("Fltr") or {}).get("puppetShapeList") or []
        if shapes:  # Puppet Warp smart filter: triangles moved in document space
            shape = shapes[0]
            original = np.frombuffer(shape["originalVertexArray"], "<f4").reshape(-1, 2)
            deformed = np.frombuffer(shape["deformedVertexArray"], "<f4").reshape(-1, 2)
            triangles = np.frombuffer(shape["indexArray"], "<i4").reshape(-1, 3)
            mapping["puppet"] = {"original": original.round(4).tolist(),
                                 "deformed": deformed.round(4).tolist(),
                                 "triangles": triangles.tolist()}
    return mapping


BLEND_NAMES = {"norm": "normal", "mul ": "multiply"}


def import_psd_template(path: Path, out_dir: Path) -> dict:
    psd = read_psd(path)
    placed = [l for l in psd.layers if l.placed is not None]
    pixels = [l for l in psd.layers if l.placed is None and l.image is not None]
    if len(placed) != 1 or not pixels:
        raise ValueError(f"{path.name}: expected one placed flag layer and a base layer")
    flag, base = placed[0], pixels[0]
    out_dir.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGBA", (psd.width, psd.height))
    canvas.alpha_composite(base.image, base.box[:2])
    canvas.save(out_dir / "base.png")
    template = {
        "name": path.stem.replace(" (Smart Object)", ""),
        "size": [psd.width, psd.height],
        "base": "base.png",
        "flag_blend": BLEND_NAMES.get(flag.blend, "normal"),
        "flag_opacity": round(flag.opacity, 3),
        "clip": "base",
        "mapping": placed_mapping(flag),
    }
    if psd.linked_files:
        try:
            sample = Image.open(io.BytesIO(psd.linked_files[0])).convert("RGBA")
            sample.save(out_dir / "sample_flag.png")
            template["sample_flag"] = "sample_flag.png"
        except OSError:
            pass
    (out_dir / "template.json").write_text(json.dumps(template, indent=1), encoding="utf-8")
    return template


def _flood(open_mask: np.ndarray, start: tuple[int, int]) -> np.ndarray:
    h, w = open_mask.shape
    seen = np.zeros_like(open_mask)
    stack = [start]
    while stack:
        y, x = stack.pop()
        if 0 <= y < h and 0 <= x < w and open_mask[y, x] and not seen[y, x]:
            seen[y, x] = True
            stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    return seen


def import_png_template(path: Path, out_dir: Path, kind: str) -> dict:
    """An overlay drawn over the flag. kind 'frame': the flag fills the area enclosed
    by the opaque frame. kind 'cloth': the flag is clipped to the overlay's silhouette."""
    image = Image.open(path).convert("RGBA")
    alpha = np.asarray(image)[..., 3] / 255
    h, w = alpha.shape
    out_dir.mkdir(parents=True, exist_ok=True)
    image.save(out_dir / "overlay.png")
    template = {"name": path.stem, "size": [w, h], "overlay": "overlay.png", "flag_blend": "normal",
                "flag_opacity": 1.0}
    if kind == "frame":
        inside = _flood(alpha < 0.85, (h // 2, w // 2))
        ys, xs = np.where(inside)
        rect = [int(xs.min()) - 1, int(ys.min()) - 1, int(xs.max()) + 2, int(ys.max()) + 2]
        template.update(clip="none", mapping={"kind": "rect", "rect": rect})
    else:
        solid = alpha > 0.06
        # largest region only (drops stray specks), holes filled
        ys, xs = np.where(solid)
        cy, cx = int(np.median(ys)), int(np.median(xs))
        region = _flood(solid, (cy, cx))
        silhouette = ~_flood(~region, (0, 0))
        ys, xs = np.where(silhouette)
        rect = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        # soften the staircase edge into an anti-aliased one
        big = Image.fromarray((silhouette * 255).astype(np.uint8)).resize((w * 4, h * 4), Image.BICUBIC)
        big = big.filter(ImageFilter.GaussianBlur(3)).point(lambda v: 255 if v > 140 else (0 if v < 115 else (v - 115) * 10))
        soft = np.asarray(big.resize((w, h), Image.BOX))
        mask = np.zeros((h, w, 4), np.uint8)
        mask[..., 3] = soft
        Image.fromarray(mask, "RGBA").save(out_dir / "clip_mask.png")
        template.update(clip="mask", clip_mask="clip_mask.png", mapping={"kind": "rect", "rect": rect})
    (out_dir / "template.json").write_text(json.dumps(template, indent=1), encoding="utf-8")
    return template


if __name__ == "__main__":
    source = Path(sys.argv[1])
    target = Path(__file__).resolve().parent / "flag_templates"
    for name in ("Flag Waving.psd", "Flag Sideways (Smart Object).psd"):
        result = import_psd_template(source / name, target / Path(name).stem.replace(" (Smart Object)", ""))
        print(result["name"], result["mapping"]["kind"], result["mapping"]["source_size"])
    for name, kind in (("Flag Overlay2.png", "frame"), ("Flag Overlay.png", "cloth")):
        result = import_png_template(source / name, target / Path(name).stem, kind)
        print(result["name"], kind, result["mapping"]["rect"])
