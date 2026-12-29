"""Build the water surfaces that cover the Lower Crabspian Sea and the Great Lake once their dams are gone.

    python agent_tools/build_flood_water.py          build shader, mesh and textures
    python agent_tools/build_flood_water.py check    compile the shader and test the mesh, writes nothing

The shader is the installed game's pdxmesh.shader plus the effects (water, Vasmar leaves) in
templates/lok_water.shader.txt, so run this again after a game update.
See agent_configuration/mechanics/flooded_sea.md.
"""
import ctypes
import functools
import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
GAME = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV")
FX = GAME / "gfx/FX"
SHADER = ROOT / "gfx/FX/pdxmesh.shader"
STRAIT = ROOT / "gfx/FX/strait.shader"  # From apply_moon_map.py. This tool only adds its own lines.
MODELS = ROOT / "gfx/models"
# Name: the flooded states and the width of the map window, which must leave a margin around them.
WATERS = {
    "lok_lower_crabspian_sea": ((183, 201, 1319, 1320, 1321, 1322, 1323, 1324), 256),  # dismantle_katlantropa_dam
    "lok_great_lake": ((1022, 1023, 1024, 1025), 128),  # flood_great_lake
}

ZOOM = 4  # Texels per map pixel. Left half of the texture: seabed colour and shore. Right half: see surface().
CELL = 4  # Map pixels per mesh square.
SHORE = 1.2  # Map pixels over which the water fades out at the shore.
REACH = 2.2  # How far it goes over the land, to hide the borders that the game draws on the shore.
LINE_RANGE = 4  # Map pixels from a province line that the texture can tell apart.
# Values the engine gives its shaders, only for the test compile.
ENGINE = "".join(f"#define {k} {v}\n" for k, v in dict(MAP_SIZE_X="4096.0f", MAP_SIZE_Y="3072.0f", MAP_POW2_X="1.0f", MAP_POW2_Y="1.0f",
                                                      FOW_POW2_X="1.0f", FOW_POW2_Y="1.0f").items())
SEA_JOIN = 5  # The same where it meets the real sea.
NEARBY = 250  # Map pixels around the window in which the sea gives the water its colours.
PROFILE = 50  # Map pixels from the shore at which the water has its darkest colour.


# --- Map --------------------------------------------------------------------------------

@functools.cache
def world():
    """Every map pixel's province colour, the colours by province, the sea's mask, and the water's colours."""
    p = np.asarray(Image.open(ROOT / "map/provinces.bmp").convert("RGB")).astype(np.int32)
    code = p[..., 0] << 16 | p[..., 1] << 8 | p[..., 2]
    colour, sea, lake = {}, [], []
    for line in (ROOT / "map/definition.csv").read_text("latin1").splitlines():
        r = line.split(";")
        if r[0].isdigit():
            colour[int(r[0])] = int(r[1]) << 16 | int(r[2]) << 8 | int(r[3])
            if r[4] in ("sea", "lake"):
                (sea if r[4] == "sea" else lake).append(colour[int(r[0])])
    sea_mask = np.isin(code, sea)
    tint = np.asarray(Image.open(ROOT / "map/terrain/colormap_water_0.dds").convert("RGB").resize(code.shape[::-1], Image.BILINEAR), np.float32)
    return code, colour, set(lake), sea_mask, tint


def provinces_of(state):
    file, = [f for f in (ROOT / "history/states").glob(f"{state}*.txt") if re.match(rf"{state}\D", f.name)]
    return re.search(r"provinces\s*=\s*\{([^}]*)", file.read_text("utf-8-sig"))[1].split()


def area(states, window):
    """Masks of the flooded states and each of their lakes, and the map row and column where the window starts."""
    code, colour, lake = world()[:3]
    provinces = [i for state in states for i in provinces_of(state)]
    flooded = np.isin(code, [colour[int(i)] for i in provinces])
    ys, xs = np.nonzero(flooded)
    top, left = (ys.min() + ys.max() + 1 - window) // 2, (xs.min() + xs.max() + 1 - window) // 2
    assert np.ptp(ys) < window - 24 and np.ptp(xs) < window - 24
    lakes = [code == colour[int(i)] for i in provinces if colour[int(i)] in lake]
    return flooded, lakes, top, left


def neighbour(flooded, sea, near):
    """The basin of open sea next to the flooded area: the strategic region that touches it and the ones around that."""
    code, colour = world()[:2]
    regions = []
    for file in (ROOT / "map/strategicregions").glob("*.txt"):
        provinces = [colour[int(i)] for i in re.search(r"provinces\s*=\s*\{([^}]*)", file.read_text("utf-8-sig"))[1].split()]
        mask = np.isin(code[near], provinces) & sea[near]
        if mask.any():
            regions.append(mask)
    basin = flooded[near]
    for _ in range(2):
        border = ndimage.binary_dilation(basin, iterations=2)
        basin = np.any([mask for mask in regions if (mask & border).any()], 0)
    return basin


def has_crossing(states):
    """Whether a crossing of the map runs through these states."""
    own = set()
    for state in states:
        own |= set(provinces_of(state))
    rows = (line.split(";") for line in (ROOT / "map/adjacencies.csv").read_text("latin1").splitlines()[1:])
    return any(own & {f for f in (row[0], row[1], row[3])} for row in rows if len(row) > 3)


def tint_profile(tint, sea, region):
    """Median colour of the neighbouring sea region by distance from the shore."""
    distance, rows = np.where(region, ndimage.distance_transform_edt(sea), 0), []
    for d in range(PROFILE + 1):
        ring = (distance >= max(1, d - 1)) & (distance < d + 2)
        rows.append(np.median(tint[ring], 0) if ring.sum() > 50 else rows[-1])  # Deeper than that sea gets: its deepest colour.
    return ndimage.gaussian_filter1d(np.array(rows), 2, axis=0, mode="nearest")


def reflection(size):
    """The upper half of the sea's reflection cube, unrolled around straight up (paraboloid map)."""
    data = (GAME / "map/terrain/reflection.dds").read_bytes()
    side, mips = struct.unpack_from("<I", data, 16)[0], struct.unpack_from("<I", data, 28)[0]
    assert struct.unpack_from("<I", data, 88)[0] == 32
    step = sum(max(1, side >> i) ** 2 * 4 for i in range(mips))
    faces = np.stack([np.frombuffer(data, np.uint8, side * side * 4, 128 + i * step).reshape(side, side, 4)[..., 2::-1] for i in range(6)])
    # The shader reads uv = R.xz / (1 + R.y) * 0.48 + 0.5.
    grid = ((np.arange(size) + .5) / size - .5) / .48
    a, b = np.meshgrid(grid, grid)
    square = a * a + b * b
    ray = np.stack([2 * a, 1 - square, 2 * b], -1) / (1 + square)[..., None]
    x, y, z = np.moveaxis(ray, -1, 0)
    ax, ay, az = abs(x), abs(y), abs(z)
    face = np.where((ax >= ay) & (ax >= az), np.where(x > 0, 0, 1), np.where(ay >= az, np.where(y > 0, 2, 3), np.where(z > 0, 4, 5)))
    s = np.choose(face, [-z, z, x, x, x, -x])
    t = np.choose(face, [-y, -y, z, -z, -y, -y])
    m = np.maximum(np.maximum(ax, ay), az)
    u, v = ((q / m * .5 + .5) * side - .5 for q in (s, t))
    u, v = (np.clip(q, 0, side - 1.001) for q in (u, v))
    i, j = u.astype(int), v.astype(int)
    fu, fv = (u - i)[..., None], (v - j)[..., None]
    return ((faces[face, j, i] * (1 - fu) + faces[face, j, i + 1] * fu) * (1 - fv)
            + (faces[face, j + 1, i] * (1 - fu) + faces[face, j + 1, i + 1] * fu) * fv)


def nearness(edge):
    """1 on a line and 0 from LINE_RANGE map pixels away."""
    if not edge.any():
        return np.zeros(edge.shape)
    return 1 - np.clip(ndimage.distance_transform_edt(~edge) / ZOOM / LINE_RANGE, 0, 1)


def province_lines(lakes, sea, cut, away):
    """Nearness to the thin borders between the lakes, continued to the new shore, and to the thick one with the open sea."""
    zoom = ZOOM

    def grow(mask):
        return ndimage.gaussian_filter(np.kron(mask.astype(np.float32), np.ones((zoom, zoom))), zoom * 1.2, mode="nearest")

    # Every place belongs to the nearest lake. Smoothing takes the stairs out of the lines.
    nearest = np.argmin([ndimage.distance_transform_edt(~mask[cut]) for mask in lakes], 0)
    owner = np.argmax([grow(nearest == i) for i in range(len(lakes))], 0)

    def edges(mask):
        edge = np.zeros(mask.shape, bool)
        edge[:, 1:] |= mask[:, 1:] != mask[:, :-1]
        edge[1:] |= mask[1:] != mask[:-1]
        return edge

    region = edges(grow(sea[cut]) > .5)  # Only where the two waters touch, not along the sea's other coasts.
    return nearness(edges(owner)), nearness(region & (away < away[region].min() + 1))


def surface(states, window):
    """The texture as float RGBA and the window's corner.

    Left half: seabed colour, alpha the shore, a flat seabed swatch in the lower right corner.
    Right half: alpha nearness to a thin line, upper left quarter the sky, lower left quarter nearness to a thick line.
    """
    size, half = window * ZOOM, window * ZOOM // 2
    flooded, lakes, top, left = area(states, window)
    sea, tint = world()[3:]
    near = slice(max(top - NEARBY, 0), top + window + NEARBY), slice(max(left - NEARBY, 0), left + window + NEARBY)
    profile = tint_profile(tint[near], sea[near], neighbour(flooded, sea, near))
    cut = slice(top, top + window), slice(left, left + window)
    zoom = ZOOM

    def smooth(mask):  # Twice the map's resolution, without the stairs of the province pixels.
        return ndimage.gaussian_filter(np.kron(mask[cut].astype(np.float32), np.ones((zoom, zoom))), zoom * .8, mode="nearest") > .5

    def inside(mask):
        return ndimage.distance_transform_edt(mask) / zoom

    flood, open_sea = smooth(flooded), smooth(sea)
    wet = smooth(flooded | sea)
    depth = inside(wet) - inside(~wet)
    away = inside(~flood)  # On land the water ends just past its own shore, in the open sea it fades out.
    alpha = np.where(open_sea, np.clip((depth + REACH) / SHORE, 0, 1) * (1 - np.clip(away / SEA_JOIN, 0, 1)), np.clip((REACH - away) / SHORE, 0, 1))
    own = np.stack([np.interp(np.clip(depth, 0, PROFILE), range(PROFILE + 1), profile[:, c]) for c in range(3)], -1)
    real = np.kron(tint[cut], np.ones((zoom, zoom, 1)))
    near = np.clip(inside(~open_sea) / 25, 0, 1)[..., None]  # The real colour at the old dam, ours further in.
    out = np.zeros((size, size * 2, 4), np.float32)
    out[:, :size, :3] = ndimage.gaussian_filter(real * (1 - near) + own * near, (2, 2, 0))
    out[:, :size, 3] = alpha * 255
    seabed = np.asarray(Image.open(GAME / "map/terrain/underwater_terrain_0.dds").convert("RGB")).reshape(-1, 3).mean(0)
    assert not alpha[-size // 8:, -size // 8:].any(), "the seabed swatch overlaps the water"
    out[size - size // 16:, size - size // 16:size, :3] = seabed
    thin, thick = province_lines(lakes, sea, cut, away)
    out[:, size:, 3] = thin * 255
    out[:half, size:size + half, :3] = reflection(half)
    out[half:, size:size + half, :3] = (thick[::2, ::2] + thick[1::2, ::2] + thick[::2, 1::2] + thick[1::2, 1::2])[..., None] / 4 * 255
    return out, top, left, flooded.shape[0]


def dds(path, image, mips=7):
    """Uncompressed, because block compression shows in such smooth colours."""
    levels = [image]
    for _ in range(mips - 1):
        a = levels[-1]
        levels.append((a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4)
    h, w = image.shape[:2]
    head = struct.pack("<4s7I44x8I5I", b"DDS ", 124, 0x2100F, h, w, w * 4, 0, mips,
                       32, 0x41, 0, 32, 0xFF0000, 0xFF00, 0xFF, 0xFF000000, 0x401008, 0, 0, 0, 0)
    assert len(head) == 128
    path.write_bytes(head + b"".join(np.clip(a[..., [2, 1, 0, 3]] + .5, 0, 255).astype(np.uint8).tobytes() for a in levels))


# --- Mesh -------------------------------------------------------------------------------

def head(depth, name):
    return b"[" * depth + name.encode() + b"\0"


def prop(name, values, kind="f"):
    out = b"!" + bytes([len(name)]) + name.encode() + kind.encode()
    if kind == "s":
        return out + struct.pack("<I", len(values)) + b"".join(struct.pack("<I", len(v) + 1) + v.encode() + b"\0" for v in values)
    flat = np.asarray(values).ravel()
    return out + struct.pack("<I", flat.size) + flat.astype("<f4" if kind == "f" else "<i4").tobytes()


def mesh(name, image, top, left, rows):
    """Squares wherever the water is visible. The tangent holds the map position of the mesh's centre."""
    texels, size = CELL * ZOOM, image.shape[0]
    window = size // ZOOM
    alpha = image[:, :size, 3]
    used = alpha.reshape(size // texels, texels, size // texels, texels).max((1, 3)) > 0
    used = ndimage.binary_dilation(used)
    number, p, uv, tri = {}, [], [], []

    def corner(r, c):
        if (r, c) not in number:
            number[r, c] = len(p)
            p.append((c * CELL - window / 2, 0, window / 2 - r * CELL))
            uv.append((c * CELL / window / 2, r * CELL / window))
        return number[r, c]

    for r, c in zip(*np.nonzero(used)):
        a, b, d, e = corner(r, c), corner(r, c + 1), corner(r + 1, c), corner(r + 1, c + 1)
        tri += [(a, b, d), (b, e, d)]
    p, tri = np.array(p, float), np.array(tri)
    # A pixel's centre is a whole number on the map: column x, row rows - 1 - z.
    centre = left - .5 + window / 2, rows - 1 - (top - .5 + window / 2)
    n = np.tile([0., 1, 0], (len(p), 1))
    ta = np.tile([centre[0], 0, centre[1], 1], (len(p), 1))
    lo, hi = p.min(0) - [0, 1, 0], p.max(0) + [0, 1, 0]
    out = b"@@b@" + prop("pdxasset", [1, 0], "i") + head(1, "object") + head(2, name) + head(3, "mesh")
    out += prop("p", p) + prop("n", n) + prop("ta", ta) + prop("u0", uv) + prop("tri", tri, "i")
    out += prop("boundingsphere", [0, 0, 0, 400])  # Generous: the shader places the surface, not the entity.
    out += head(4, "aabb") + prop("min", lo) + prop("max", hi)
    out += head(4, "material") + prop("shader", ["PdxMeshLokWater"], "s") + prop("diff", [name + ".dds"], "s")
    out += prop("n", ["lok_water_lean1.dds"], "s") + prop("spec", ["lok_water_lean2.dds"], "s")
    out += head(1, "locator")
    turn = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])[:, 1]
    assert (turn > 0).all(), "triangles face down"
    visible = np.nonzero(alpha > 0)
    z, x = ((v.min() / ZOOM, v.max() / ZOOM) for v in visible)
    box = left + x[0], left + x[1], rows - 1 - top - z[1], rows - 1 - top - z[0]
    return out, centre, len(tri), box


# --- Shader -----------------------------------------------------------------------------

def shader():
    text = (FX / "pdxmesh.shader").read_text("utf-8").replace("\r\n", "\n")
    parts = dict(re.findall(r"^#@ (\w+)\n(.*?)(?=^#@ |\Z)", (ROOT / "agent_tools/templates/lok_water.shader.txt").read_text("utf-8"), re.S | re.M))
    for key, mark in (("VERTEX", "\tMainCode VertexPdxMeshStandardSkinned\n"), ("PIXEL", "\tMainCode PixelPdxMeshBorder\n"), ("EFFECT", "Effect PdxMeshStandard\n")):
        assert text.count(mark) == 1, f"the game's shader changed: {mark.strip()}"
        text = text.replace(mark, parts[key].rstrip("\n") + "\n\n" + mark)
    # The game's alpha test drops every pixel below full opacity, so leaves vanish in the small mipmaps.
    test = "\t\t\tclip(vDiffuse.a - 1.0);\n"
    spot = text.index(test, text.index("\tMainCode PixelPdxMeshStandard\n"))
    assert spot < text.index("\tMainCode PixelPdxMeshLokWater\n"), "the game's alpha test moved"
    text = text[:spot] + "\t\t#ifdef LOK_FOLIAGE\n\t\t\tclip(vDiffuse.a - 0.4);\n\t\t#else\n" + test + "\t\t#endif\n" + text[spot + len(test):]
    # Glass keeps the alpha of its texture.
    end = "\t\t\treturn float4(vColor, max(alpha, MinMeshAlpha));\n"
    assert text.count(end) == 1, "the game's last line moved"
    text = text.replace(end, "\t\t#ifdef LOK_GLASS\n\t\t\treturn float4(vColor, vDiffuse.a);\n\t\t#else\n" + end + "\t\t#endif\n")
    return "# Base game pdxmesh.shader with PdxMeshLokWater, PdxMeshLokFoliage and PdxMeshLokGlass added by agent_tools/build_flood_water.py. Do not edit here.\n" + text


def strait(boxes):
    """The mod's strait.shader without the crossing marks in our waters. They show through the surface, whatever their height."""
    text = STRAIT.read_text("utf-8").replace("\r\n", "\n")
    text = re.sub(r"\t\t\t// LOK flood water.*?// End of LOK flood water\n", "", text, flags=re.S)
    mark = "\t\t\tfloat4 vColor = tex2D( DiffuseTexture, v.vUV );\n"
    assert text.count(mark) == 1
    lines = "".join(f"\t\t\tif (v.vPos.x > {x0 - 6:.1f}f && v.vPos.x < {x1 + 6:.1f}f && v.vPos.z > {z0 - 6:.1f}f && v.vPos.z < {z1 + 6:.1f}f)\n\t\t\t{{\n\t\t\t\tvColor.a = 0.0f;\n\t\t\t}}\n"
                    for x0, x1, z0, z1 in boxes)
    return text.replace(mark, mark + "\t\t\t// LOK flood water: no crossing marks in these lakes.\n" + lines + "\t\t\t// End of LOK flood water\n")


def hlsl(text, stage, entry):
    """The program the game would build, for a syntax check with Windows' own compiler."""
    bodies = [text if name is None else (FX / name).read_text("utf-8", "replace")
              for name in ("constants.fxh", "standardfuncsgfx.fxh", "shadow.fxh", "tiled_pointlights.fxh", "fow.fxh", None)]
    out = [(FX / "defines_hlsl_dx11.fxh").read_text("utf-8"), "\n", ENGINE]
    for body in bodies:
        plain = re.sub(r"\[\[.*?\]\]", lambda m: re.sub(r"[^\n]", " ", m[0]), body, flags=re.S)  # Same offsets, no code.
        plain = re.sub(r"#[^\n]*", lambda m: " " * len(m[0]), plain)
        spots = [(m.start(), m.end(), m[1], m[2], "") for m in re.finditer(r"ConstantBuffer\(\s*(\d+)\s*,\s*(\d+)\s*\)", plain)]
        spots += [(m.start(), m.end(), None, None, m[1]) for m in re.finditer(r"VertexStruct\s+(\w+)", plain)]
        spots += [(m.start(), m.end(), "code", None, m[1] or "") for m in re.finditer(r"\bMainCode\s+(\w+)|\bCode\b", plain)]
        for start, end, kind, _, name in sorted(spots):
            before = plain[:start]
            blocks = [b for b in ("VertexShader", "PixelShader") if re.search(rf"^{b}\s*=\s*$|^{b}\s*=\s*\{{", before, re.M)]
            current = max(blocks, key=lambda b: [m.start() for m in re.finditer(rf"^{b}\s*=", before, re.M)][-1], default=None)
            if current and re.search(r"^\}", before[[m.start() for m in re.finditer(rf"^{current}\s*=", before, re.M)][-1]:], re.M):
                current = None
            if current not in (None, stage):
                continue
            if kind == "code":
                if name and name != entry:
                    continue
                a = body.index("[[", start) + 2
                out.append(body[a:body.index("]]", a)])
            else:
                a = body.index("{", end)
                inner = body[a:body.index("}", a) + 1]
                inner = re.sub(r"^\s*(#//.*|@.*)$", "", inner, flags=re.M)
                inner = inner.replace("PDX_POSITION", "SV_POSITION")
                out.append((f"cbuffer CB{len(out)} " if kind else f"struct {name} ") + inner + ";\n")
    code = "".join(out)
    names = re.findall(r"^\t\t(\w+) =\s*\n\t\t\{(.*?)^\t\t\}", text, re.S | re.M)
    samplers = "".join(f"Texture{'Cube' if 'Cube' in b else '2D'} {n}_T; SamplerState {n}_S;\n#define {n} CreateSampler{'Cube' if 'Cube' in b else '2D'}({n}_T, {n}_S)\n" for n, b in names)
    if stage == "PixelShader":
        code = code.rpartition("float4 main(")
        code = code[0] + samplers + code[1] + code[2]
    return code.replace("PDX_COLOR", "SV_TARGET").replace("\r", "")


def compile_shader(text, stage, entry, defines=()):
    source = ("".join(f"#define {d}\n" for d in defines) + hlsl(text, stage, entry)).encode()
    lib = ctypes.WinDLL("d3dcompiler_47.dll")
    code, errors = ctypes.c_void_p(), ctypes.c_void_p()
    result = lib.D3DCompile(source, ctypes.c_size_t(len(source)), entry.encode(), None, None, b"main",
                            b"vs_4_0" if stage == "VertexShader" else b"ps_4_0", 0, 0, ctypes.byref(code), ctypes.byref(errors))
    message = ""
    if errors:
        table = ctypes.cast(ctypes.cast(errors, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        pointer = ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p)(table[3])(errors)
        message = ctypes.string_at(pointer).decode(errors="replace")
    return result == 0, message, source.decode()


def main():
    text = shader()
    leaves = ("ALPHA_TEST", "LOK_FOLIAGE", "EMISSIVE", "PDX_IMPROVED_BLINN_PHONG", "RIM_LIGHT")
    glass = ("LOK_GLASS", "PDX_IMPROVED_BLINN_PHONG")
    for stage, entry, defines in (("VertexShader", "VertexPdxMeshStandardSkinned", glass), ("PixelShader", "PixelPdxMeshStandard", glass),
                                  ("VertexShader", "VertexPdxMeshStandardSkinnedShadow", ()), ("PixelShader", "PixelPdxMeshNoShadow", ()),
                                  ("VertexShader", "VertexPdxMeshStandard", ()), ("PixelShader", "PixelPdxMeshStandard", ()),
                                  ("VertexShader", "VertexPdxMeshStandardSkinned", leaves), ("PixelShader", "PixelPdxMeshStandard", leaves),
                                  ("PixelShader", "PixelPdxMeshAlphaBlendShadow", ()),
                                  ("VertexShader", "VertexPdxMeshLokWater", ()), ("PixelShader", "PixelPdxMeshLokWater", ())):
        good, message, source = compile_shader(text, stage, entry, defines)
        errors = [m for m in message.splitlines() if "error" in m]
        print(entry, "compiles" if good else "FAILS", *errors[:8], sep="\n  " if errors else " ")
        if not good:
            (ROOT / "agent_tools/cache" / f"{entry}.hlsl").write_text(source, "utf-8")
            sys.exit(1)
    built, boxes = {}, []  # The boxes in which crossing marks are hidden.
    for name, (states, window) in WATERS.items():
        image, top, left, rows = surface(states, window)
        data, centre, count, box = mesh(name, image, top, left, rows)
        built[name] = image, data
        print(name, "middle", image[len(image) // 2, len(image) // 2, :3].round(), "darkest", image[:, :len(image), :3][image[:, :len(image), 3] > 250].min(0).round())
        if has_crossing(states):
            boxes.append(box)
        print(f"{name}: {count} triangles, centre x {centre[0]} z {centre[1]}, window column {left} row {top}")
    marks = strait(boxes)
    for stage in ("VertexShader", "PixelShader"):
        good, message, _ = compile_shader(marks, stage, stage)
        print("strait", stage, "compiles" if good else message)
        if not good:
            sys.exit(1)
    if "check" in sys.argv:
        installed = SHADER.read_text("utf-8").replace("\r\n", "\n") == text and STRAIT.read_text("utf-8").replace("\r\n", "\n") == marks and all((MODELS / f"{name}.mesh").read_bytes() == data for name, (_, data) in built.items())
        print("installed files are current" if installed else "installed files DIFFER, run the build")
        sys.exit(not installed)
    STRAIT.write_bytes(marks.replace("\n", "\r\n").encode("utf-8"))
    SHADER.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
    for name, (image, data) in built.items():
        (MODELS / f"{name}.mesh").write_bytes(data)
        dds(MODELS / f"{name}.dds", image)
        preview = np.clip(image, 0, 255).astype(np.uint8)
        Image.fromarray(np.concatenate([preview[..., :3], np.repeat(preview[..., 3:], 3, 2)], 1)).resize((1600, 400)).save(ROOT / f"agent_tools/cache/{name}.png")
    for lean in ("lean1", "lean2"):
        (MODELS / f"lok_water_{lean}.dds").write_bytes((GAME / f"map/terrain/{lean}.dds").read_bytes())


if __name__ == "__main__":
    main()
