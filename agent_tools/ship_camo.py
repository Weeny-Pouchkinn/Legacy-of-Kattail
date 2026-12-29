"""Paint the warships in dazzle camouflage and install them for the nations with dazzle vehicles.

    python agent_tools/ship_camo.py [prepare paint render sheet] [--only NAME ...]    the preview, which installs nothing
    python agent_tools/ship_camo.py install [--only NAME ...]    meshes, textures and icons, then the text files
    python agent_tools/ship_camo.py scripts    only the generated text files
    python agent_tools/ship_camo.py check    follow every installed name to its files

Takes the installed ships as they are, gives them a layout where every surface has its own place in the texture (most
of them share and mirror parts of it), and paints the pattern of vehicle_camo.py on everything above the waterline.
Decks and markings stay as they are, and hulls are black below the water (user decision). The sheet is agent_tools/output/ship_camo/dazzle.png.
"""
import argparse
import re
import subprocess
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

import install_camo as C
import install_ships as I
import ship_models as M
import unit_layout as L
import vehicle_camo as V

OUTPUT = V.ROOT / "agent_tools/output/ship_camo"
SHIPS = {"destroyer": "Frigate", "light_cruiser": "Destroyer", "heavy_cruiser": "Cruiser", "battleship": "Battleship",
         "super_heavy_battleship": "Super-heavy battleship", "carrier": "Carrier", "supercarrier": "Supercarrier",
         "battlecarrier": "Battlecarrier", "submarine": "Submarine", "ballistic_submarine": "Ballistic submarine"}
WATERLINE = .03  # Share of the height above the water that keeps the dark line of the hull. The water is at height zero.
DECK = .8  # Surfaces that point up more than this are decks.
# The super-heavy battleship has sloping flanks, and submarines have no deck.
DECKS = {"super_heavy_battleship": .97, "submarine": 2, "ballistic_submarine": 2}
VIEW = (-1, -.35, .45)
SCHEME = "dazzle"
BANDS, ICON_BANDS = 62, 27  # The bands of the map model would only be noise on an icon.
BOTTOM = (27, 28, 31)
ICONS = "gfx/interface/technologies/ship_camo/"
SPRITES = "interface/LOK_ship_camo_icons.gfx"
# The mesh each ship copies, and the entities it needs: name to give, entity to copy.
ENTITIES = {
    "destroyer": ("generic_destroyer_mesh", {"destroyer": "destroyer"}),
    "light_cruiser": ("generic_light_cruiser_mesh", {"light_cruiser": "light_cruiser"}),
    "heavy_cruiser": ("generic_heavy_cruiser_mesh", {"heavy_cruiser": "heavy_cruiser"}),
    "battleship": ("generic_battleship_mesh", {"battleship": "battleship"}),
    "super_heavy_battleship": ("generic_super_heavy_battleship_mesh", {"super_heavy_battleship": "super_heavy_battleship", "SH_battleship": "super_heavy_battleship"}),
    "carrier": ("generic_carrier_mesh", {"carrier": "carrier"}),
    "supercarrier": ("lok_shtorm_mesh", {"carrier_2": "carrier"}),
    "battlecarrier": ("lok_cvgn90_mesh", {"carrier_3": "carrier_3"}),
    "submarine": ("generic_submarine_mesh", {"submarine": "submarine"}),
    "ballistic_submarine": ("lok_tk17_mesh", {"ballistic_submarine": "submarine"}),
}


def key(name):
    return f"ship_{name}"


for ship, title in SHIPS.items():
    file = L.UNITS / ship / f"lok_{ship}"
    # Hulls are long and low, so they need far more bands than a tank of the same length.
    V.VEHICLES[key(ship)] = dict(label=title, mesh=file, texture=f"{file}_diffuse", paint="all", detail=.5, seams=0,
                                 dazzle=dict(bands=BANDS, panels=9, lean=-.7 if ship in DECKS else .7))


def prepare(name):
    V.bake(key(name))
    path = V.CACHE / f"{key(name)}_bake.npz"
    store = dict(np.load(path))
    _, a = V.read_mesh(V.UNITS / name / f"lok_{name}.mesh")
    p, tri = a["p"], a["tri"]
    normal = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
    up = np.abs(normal[:, 1]) / np.maximum(np.linalg.norm(normal, axis=1), 1e-9)
    up *= np.sign(a["n"][tri][:, :, 1].sum(1))  # The sides of a carrier lean out and face down. They are no decks.
    base = store["base"].astype(int)
    red = base[..., 0] > base[..., 1:].max(-1) * 1.5
    store["painted"] &= (up[store["face"]] < DECKS.get(name, DECK)) & (store["points"][..., 1] > p[:, 1].max() * WATERLINE) & ~red
    height = store["points"][..., 1] / p[:, 1].max()
    under = ~store["painted"] & ((height < WATERLINE) | red & (height < .15))
    light = base.mean(-1)[under]
    store["base"][under] = (np.array(BOTTOM) * (light / np.median(light)).clip(.8, 1.25)[:, None]).round()
    np.savez(path, **store)
    return f"{name}: {store['painted'][store['used']].mean():.0%} painted"


def paint(name):
    look, picture = V.VEHICLES[key(name)]["dazzle"], V.CACHE / f"{key(name)}_{SCHEME}.png"
    look["bands"] = ICON_BANDS
    V.paint(key(name), [SCHEME])
    picture.replace(M.CACHE / f"{name}@{SCHEME}_paint.png")
    look["bands"] = BANDS
    V.paint(key(name), [SCHEME])


def sheet(names):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    cell, row = 960, 350
    image = Image.new("RGB", (cell * 2, row * -(-len(names) // 2)), (203, 209, 222))
    draw = ImageDraw.Draw(image)
    for i, name in enumerate(names):
        x, y = i % 2 * cell, i // 2 * row
        view = Image.open(V.CACHE / f"{key(name)}_{SCHEME}_icon.png").convert("RGBA")
        view = view.crop(view.getbbox())
        view = view.resize((900, round(view.height * 900 / view.width)), Image.LANCZOS)
        image.paste(view, (x + 30, y + 36 + max(0, (row - 46 - view.height) // 2)), view)
        draw.text((x + 14, y + 10), SHIPS[name], fill=(20, 24, 30), font_size=26)
    image.save(OUTPUT / f"{SCHEME}.png")
    print("Wrote", OUTPUT / f"{SCHEME}.png")


# --- Install ------------------------------------------------------------------------------

def nations():
    return C.NATIONS[SCHEME].split()


def install(name):
    """A mesh of its own, because the painted ship has another texture layout. Bones and gun places stay."""
    data = (V.CACHE / f"{key(name)}.mesh").read_bytes()
    for slot, file in (("diff", L.texture(name, SCHEME)), ("n", "lok_ship_normal.dds"), ("spec", "lok_ship_specular.dds")):
        start, end = next((t[0], t[1]) for t in V.tokens(data) if t[2] == slot and t[3] == "s")
        data = data[:start] + I.A.prop(slot, [file], "s") + data[end:]
    L.model(name, f"_{SCHEME}.mesh").write_bytes(data)
    subprocess.run(["magick", str(V.CACHE / f"{key(name)}_{SCHEME}.png"), "-alpha", "off", "-define", "dds:compression=dxt1",
                    "-define", "dds:mipmaps=10", str(L.model(name, f"_{SCHEME}.dds"))], check=True)


def icon_name(file):
    return f"{ICONS}lok_{file}_{SCHEME}.dds"


def icons(names):
    (V.ROOT / ICONS).mkdir(parents=True, exist_ok=True)
    for _, model, _, _, fill, capital in M.ICONS:
        if L.unit(model) not in names:
            continue
        for tier, files in I.icon_files(model).items():
            if tier or model == "cvgn90":
                I.save_flat(M.ship_icon(f"{L.unit(model)}@{SCHEME}", tier, fill, capital), V.ROOT / icon_name(files[0]))


def scripts():
    source, meshes, entities = L.text(".gfx", skip="ship_camo.py"), [], []
    for name, (mesh, wanted) in ENTITIES.items():
        painted = f"lok_{name}_{SCHEME}_mesh"
        block = C.mesh_variant(mesh, painted, L.path(name, L.model(name, f"_{SCHEME}.mesh").name), source)
        meshes.append(re.sub(r"\n\s*(?=\n)", "", block) + "\n")
        entities += [C.clone(f"{old}_entity", f"{tag}_{new}_entity", painted) for new, old in wanted.items() for tag in nations()]
    L.install("ship_camo.py", "".join(meshes), "".join(entities))

    # Research icons, which the game also shows for the ships that a technology unlocks.
    pictures = {files[0]: icon_name(files[0]) for _, model, *_ in M.ICONS for files in I.icon_files(model).values()}
    out = ["# Generated by agent_tools/ship_camo.py. Edit its tables and run it again.\n", "spriteTypes = {\n"]
    for file in ("Technologies.gfx", "LOK_miscellaneous_icons.gfx"):
        text = re.sub(r"#[^\n]*", "", (V.ROOT / "interface" / file).read_bytes().decode("utf-8-sig"))
        for sprite, picture in re.findall(r'name\s*=\s*"GFX_([^"]+)"\s*texturefile\s*=\s*"gfx/interface/technologies/([^"/]+)\.dds"', text, re.I):
            if picture in pictures and (V.ROOT / pictures[picture]).exists():
                out += [f'\tspriteType = {{ name = "GFX_{tag}_{sprite}" textureFile = "{pictures[picture]}" }}\n' for tag in nations()]
    C.write(SPRITES, "".join(out) + "}\n")


def check():
    faults = []
    text = re.sub(r"#[^\n]*", "", "\n".join(p.read_bytes().decode("utf-8-sig", "replace") for p in (V.ROOT / "gfx/entities").glob("*.asset")))
    names, sprites = re.findall(r'name = "(\w+_entity)"', text), (V.ROOT / SPRITES).read_text(encoding="utf-8")
    for name, (_, wanted) in ENTITIES.items():
        old, new = L.model(name), L.model(name, f"_{SCHEME}.mesh")
        (bones, spots), (bones2, spots2) = I.skeleton(old), I.skeleton(new)
        a, b = V.read_mesh(old)[1], V.read_mesh(new)[1]
        same = lambda x, y: x.keys() == y.keys() and all(np.array_equal(x[k][f], y[k][f]) for k in x for f in x[k])
        if not (same(bones, bones2) and same(spots, spots2)):
            faults.append(f"{name}: bones or places differ from the grey ship")
        if a["p"][a["tri"]].tobytes() != b["p"][b["tri"]].tobytes() or not np.array_equal(a["ix"][a["tri"]], b["ix"][b["tri"]]):
            faults.append(f"{name}: shape or moving parts differ from the grey ship")
        if len(b["p"]) > 65535:
            faults.append(f"{name}: too many points")
        faults += [f"{tag}_{n}_entity is defined {names.count(f'{tag}_{n}_entity')} times" for n in wanted for tag in nations() if names.count(f"{tag}_{n}_entity") != 1]
    for path in (V.ROOT / "common/technologies").glob("*.txt"):
        tech = None
        for m in re.finditer(r"^\t(\w+)\s*=\s*\{|enable_equipments\s*=\s*\{([^}]*)\}", re.sub(r"#[^\n]*", "", path.read_bytes().decode("utf-8-sig", "replace")), re.M):
            tech = m[1] or tech
            if m[2] and re.search(r"\b(destroyer|(light|heavy)_cruiser|(SH_)?battleship|(super_|hyper_)?carrier|(ballistic_)?submarine)_\d", m[2]):
                faults += [f"no icon for {tag} {tech}" for tag in nations() if f'"GFX_{tag}_{tech}_medium"' not in sprites]
    faults += [f"no file {f}" for f in set(re.findall(r'textureFile = "([^"]+)"', sprites)) if not (V.ROOT / f).exists()]
    print("\n".join(faults) or f"Ship camouflage ok: {len(ENTITIES)} ships, {len(nations())} nations, {sprites.count('spriteType =')} icon names")
    return not faults


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stages", nargs="*", help="prepare, paint, render and sheet (the default), install, scripts or check")
    parser.add_argument("--only", nargs="+", choices=list(SHIPS), default=list(SHIPS))
    args = parser.parse_args()
    stages = args.stages or ["prepare", "paint", "render", "sheet"]
    with ProcessPoolExecutor(min(V.WORKERS, 5)) as pool:
        if "prepare" in stages:
            for name in args.only:
                V.split(key(name))
            V.blender("unwrap", [key(n) for n in args.only])
            for line in pool.map(prepare, args.only):
                print(line, flush=True)
        if "paint" in stages:
            list(pool.map(paint, args.only))
    if "render" in stages:
        V.blender("render", {key(n): dict(mesh=str(V.CACHE / f"{key(n)}.mesh"), view=VIEW, idle=None) for n in args.only}, schemes=[SCHEME])
    if "sheet" in stages:
        sheet(args.only)
    if "install" in stages:
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(install, args.only))
            list(pool.map(lambda n: M.blender("render", f"{n}@{SCHEME}"), args.only))
        icons(args.only)
    if {"install", "scripts"} & set(stages):
        scripts()
    if {"install", "scripts", "check"} & set(stages):
        raise SystemExit(0 if check() else 1)


if __name__ == "__main__":
    main()
