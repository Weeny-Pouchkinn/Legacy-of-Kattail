"""Paint the warships in dazzle, party, Mist and Measure 21 camouflage and install them for all nations, with national defaults.

    python agent_tools/ship_camo.py [prepare paint render sheet] [--only NAME ...]    the preview, which installs nothing
    python agent_tools/ship_camo.py install [--only NAME ...]    meshes, textures and icons, then the text files
    python agent_tools/ship_camo.py scripts    only the generated text files
    python agent_tools/ship_camo.py check    follow every installed name to its files

--schemes limits paint, render, sheet and install to some colours. The text always covers all of SCHEMES.

Takes the installed ships as they are, gives them a layout where every surface has its own place in the texture (most
of them share and mirror parts of it), and paints the ship patterns on everything above the waterline.
Measure 21 tints neutral decks and preserves markings. Lower hull colours follow BOTTOMS. The sheets are in agent_tools/output/ship_camo.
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
SCHEMES = ("dazzle", "party", "mist", "measure21")
MESH = "dazzle"  # All colours share this mesh, and the others swap its texture.
# The bands of the map model would only be noise on an icon. Blotches grow with the length, which is too much for a hull.
MAP_LOOK = dict(bands=62, patches=2.4)
ICON_LOOK = dict(bands=27, patches=1.7)
BOTTOM = (27, 28, 31)
BOTTOMS = {"party": (98, 58, 132), "mist": (81, 88, 96), "measure21": (95, 101, 108)}  # Colours whose hulls are not black below the water (user decision).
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


def bottom(image, store, scheme):
    """Recolour the black that prepare painted below the water, and keep its shading."""
    if scheme in BOTTOMS:
        height = store["points"][..., 1].astype(np.float32)
        under = ~store["painted"] & (height < .15 * height[store["used"]].max()) & (store["base"].max(-1) < 42)
        image[under] *= np.array(BOTTOMS[scheme], np.float32) / BOTTOM


for ship, title in SHIPS.items():
    file = L.UNITS / ship / f"lok_{ship}"
    # Hulls are long and low, so they need far more bands than a tank of the same length.
    V.VEHICLES[key(ship)] = dict(label=title, mesh=file, texture=f"{file}_diffuse", paint="all", detail=.5, seams=0, finish=bottom,
                                 dazzle=dict(panels=9, lean=-.7 if ship in DECKS else .7))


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


def mist(name):
    """Keep the same broad patches on the map and in production icons."""
    k = key(name)
    with np.load(V.CACHE / f"{k}_bake.npz") as data:
        base = data["base"].astype("f")
        p = data["points"].astype("f")
        mask = data["painted"]
        use = data["used"]
        length = np.ptp(p[use, 2])
        height = p[use, 1].max()
        y_pos = p[:, :, 1]
        below = ~mask & ((y_pos < height * WATERLINE) | ((base.max(2) < 39) & (y_pos < height * .15)))
        base[below] = np.array(BOTTOMS["mist"])*(base[below].mean(1)/28).clip(.77, 1.22)[:, None]
        x, y, z = p[mask].T/length
        rng = np.random.default_rng(list(SHIPS).index(name)+53)
        t = z-z.min()
        # Smooth patches projected through the hull, biased along slanted bands.
        from scipy.ndimage import map_coordinates
        u = t+.88*y+.19*x

        def cloud(scale):
            grid = rng.standard_normal((28, 32, 104), dtype=np.float32)
            return map_coordinates(grid, [x*scale, y*scale*1.35, u*scale], order=3, mode="grid-wrap")

        patches = cloud(17)+.51*cloud(39)+.24*cloud(91)
        patches += .65*np.sin(52*u+1.6*np.sin(16*t)+rng.uniform(0, 6))
        tones = np.array([[101, 110, 121], [120, 129, 139], [157, 166, 175], [174, 181, 188]], "f")
        colour = tones[np.searchsorted(np.quantile(patches, [.30, .56, .73]), patches)]
        base[mask] = colour*data["detail"][mask, None]
        base *= data["shade"][:, :, None]
        V.save_texture(base, V.CACHE / f"{k}_mist.png", "mist")


def measure21(n):
    navy = (92, 123, 159)
    grey = BOTTOMS["measure21"]
    k = key(n)
    with np.load(V.CACHE / f'{k}_bake.npz') as data:
        base = data['base'].astype('f')
        y = data['points'][...,1].astype('f')
        height = y[data['used']].max()
        mask = data['painted']
        under = ~mask & ((y < height*WATERLINE) | ((base.max(2)<39) & (y < height*.15)))
        base[under] = np.array(grey)*(base[under].mean(1)/28).clip(.77,1.22)[:,None]
        # Tint neutral decking, retaining bright deck lines and coloured markings.
        deck = ~mask & ~under & (base.max(2)-base.min(2)<36)
        tone = base[deck].mean(1)
        strength = np.clip((182-tone)/52,0,1)[:,None]
        base[deck] *= 1 + strength*(np.array([.88,1.10,1.34])-1)
        base[mask] = np.array(navy)*data['detail'][mask,None]
        base *= data['shade'][:,:,None]
        path = V.CACHE / f'{k}_measure21.png'
        V.save_texture(base,path,'measure21')
        (M.CACHE / f'{n}@measure21_paint.png').write_bytes(path.read_bytes())


def paint(job):
    name, scheme = job
    if scheme == "measure21":
        return measure21(name)
    if scheme == "mist":
        mist(name)
        (M.CACHE / f"{name}@mist_paint.png").write_bytes((V.CACHE / f"{key(name)}_mist.png").read_bytes())
        return
    spec = V.VEHICLES[key(name)]
    for look in (ICON_LOOK, MAP_LOOK):
        spec["dazzle"]["bands"], spec["finer_patches"] = look["bands"], look["patches"]
        V.paint(key(name), [scheme])
        if look is ICON_LOOK:
            (V.CACHE / f"{key(name)}_{scheme}.png").replace(M.CACHE / f"{name}@{scheme}_paint.png")


def sheet(names, scheme):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    cell, row = 960, 350
    image = Image.new("RGB", (cell * 2, row * -(-len(names) // 2)), (203, 209, 222))
    draw = ImageDraw.Draw(image)
    for i, name in enumerate(names):
        x, y = i % 2 * cell, i // 2 * row
        view = Image.open(V.CACHE / f"{key(name)}_{scheme}_icon.png").convert("RGBA")
        view = view.crop(view.getbbox())
        view = view.resize((900, round(view.height * 900 / view.width)), Image.LANCZOS)
        image.paste(view, (x + 30, y + 36 + max(0, (row - 46 - view.height) // 2)), view)
        draw.text((x + 14, y + 10), SHIPS[name], fill=(20, 24, 30), font_size=26)
    image.save(OUTPUT / f"{scheme}.png")
    print("Wrote", OUTPUT / f"{scheme}.png")


# --- Install ------------------------------------------------------------------------------

# Ship-only defaults. Use the country registry's Herzlands section (MEC, not obsolete MOC)
# and is_arivoejan_tag, including NFS and tags absent at game start.
REGIONS = {
    "measure21": "BKM KAP KPE KTN LTR MUL NFS PRC SMP",
    "mist": ("AKR AUR BAS BLM CAT CLE ELO FRA HIM HYP IMF KKH KPK KSL KTV KTW KVK LIO MEC MEO MEW "
             "NAV NDB NEU NKB NKC NMI OST PAW PLI PMB POT PRL PSR PTQ PUR SIL SOB STR TAI WAC WPR ZUS"),
}


def nations():
    """Each nation that starts with painted ships, and its colour."""
    return {tag: scheme for scheme in SCHEMES for tag in (C.NATIONS | REGIONS)[scheme].split()}


def install_mesh(name):
    """A mesh of its own, because the painted ship has another texture layout. Bones and gun places stay."""
    data = (V.CACHE / f"{key(name)}.mesh").read_bytes()
    for slot, file in (("diff", L.texture(name, MESH)), ("n", "lok_ship_normal.dds"), ("spec", "lok_ship_specular.dds")):
        start, end = next((t[0], t[1]) for t in V.tokens(data) if t[2] == slot and t[3] == "s")
        data = data[:start] + I.A.prop(slot, [file], "s") + data[end:]
    L.model(name, f"_{MESH}.mesh").write_bytes(data)


def install_texture(job):
    name, scheme = job
    subprocess.run(["magick", str(V.CACHE / f"{key(name)}_{scheme}.png"), "-alpha", "off", "-define", "dds:compression=dxt1",
                    "-define", "dds:mipmaps=10", str(L.model(name, f"_{scheme}.dds"))], check=True)


def icon_name(file, scheme):
    return f"{ICONS}lok_{file}_{scheme}.dds"


def icons(names, scheme):
    (V.ROOT / ICONS).mkdir(parents=True, exist_ok=True)
    for _, model, _, _, fill, capital in M.ICONS:
        if L.unit(model) not in names:
            continue
        for tier, files in I.icon_files(model).items():
            if tier or model == "cvgn90":
                I.save_flat(M.ship_icon(f"{L.unit(model)}@{scheme}", tier, fill, capital), V.ROOT / icon_name(files[0], scheme))


DATABASE = "gfx/interface/equipmentdesigner/graphic_db/01_lok_ship_camo.txt"


def choices():
    """Use equipment IDs for pools and the matching research art for each tier."""
    stems = {"super_heavy_battleship": "SH_battleship", "supercarrier": "super_carrier",
             "battlecarrier": "hyper_carrier"}
    for _, model, *_ in M.ICONS:
        name = L.unit(model)
        for tier, files in I.icon_files(model).items():
            if tier is None and name != "battlecarrier":
                continue
            equipment = f"{stems.get(name, name)}_{tier or 1}"
            file = files[0]
            tech = {"supercarrier": "heavy_carrier", "ballistic_submarine": "heavy_submarine",
                    "battlecarrier": "hyper_carrier1"}.get(name)
            tech = (tech + ("2" if tier == 2 else "")) if tech else file
            yield equipment, name, file, f"GFX_{tech}_medium"


def sprite(file, scheme):
    return f"GFX_LOK_ship_{file}_{scheme}_medium"


def designer():
    out = ["# Generated by agent_tools/ship_camo.py. Later choices appear first.\n"]
    for scope in ["default", *nations()]:
        out.append(f"{scope} = {{\n")
        for equipment, name, file, grey in choices():
            schemes = SCHEMES[::-1] if scope == "default" else [nations()[scope]]
            icons, weight = " ".join(sprite(file, s) for s in schemes), 101
            models = " ".join(f"lok_{name}_{s}_entity" for s in schemes)
            if scope == "default":
                icons += " " + grey
                models += f" lok_{name}_grey_entity"
                weight = 100
            out.append(f"\t{equipment} = {{ pool = {{ icons = {{ {icons} }} }} "
                       f"pool = {{ weight = {weight} models = {{ {models} }} }} }}\n")
        out.append("}\n")
    return "".join(out)


def french_icons():
    for tier in ("basic", "improved", "advanced"):
        for hull in ("heavy_cruiser", "battleship"):
            file = f"{tier}_{hull}"
            yield V.ROOT / M.TECH / f"FRA_{file}.dds", V.ROOT / icon_name(file, nations()["FRA"])


def scripts():
    source, meshes, entities = L.text(".gfx", skip="ship_camo.py"), [], []
    for name, (mesh, wanted) in ENTITIES.items():
        painted = lambda scheme: f"lok_{name}_{scheme}_mesh"
        for scheme in SCHEMES:
            changes = None if scheme == MESH else {L.texture(name, MESH): L.texture(name, scheme)}
            block = C.mesh_variant(mesh, painted(scheme), L.path(name, L.model(name, f"_{MESH}.mesh").name), source, changes)
            meshes.append(re.sub(r"\n\s*(?=\n)", "", block) + "\n")
        entities += [C.clone(f"{old}_entity", f"{tag}_{new}_entity", painted(scheme)) for new, old in wanted.items() for tag, scheme in nations().items()]
        # Explicit grey aliases bypass TAG overrides when a nation with painted ships picks grey.
        base = next(iter(wanted.values())) + "_entity"
        entities.append(C.clone(base, f"lok_{name}_grey_entity", mesh))
        entities += [C.clone(base, f"lok_{name}_{scheme}_entity", painted(scheme)) for scheme in SCHEMES]
    L.install("ship_camo.py", "".join(meshes), "".join(entities))

    # Research icons, which the game also shows for the ships that a technology unlocks.
    pictures = {file for _, _, file, _ in choices()}
    out = ["# Generated by agent_tools/ship_camo.py. Edit its tables and run it again.\n", "spriteTypes = {\n"]
    for file in ("Technologies.gfx", "LOK_miscellaneous_icons.gfx"):
        text = re.sub(r"#[^\n]*", "", (V.ROOT / "interface" / file).read_bytes().decode("utf-8-sig"))
        for name, picture in re.findall(r'name\s*=\s*"GFX_([^"]+)"\s*texturefile\s*=\s*"gfx/interface/technologies/([^"/]+)\.dds"', text, re.I):
            if picture in pictures:
                out += [f'\tspriteType = {{ name = "GFX_{tag}_{name}" textureFile = "{icon_name(picture, scheme)}" }}\n' for tag, scheme in nations().items()]
    for scheme in SCHEMES:
        out += [f'\tspriteType = {{ name = "{sprite(file, scheme)}" textureFile = "{icon_name(file, scheme)}" }}\n' for _, _, file, _ in choices()]
    # Vanilla also looks up six FRA icons directly by texture name.
    for target, source in french_icons():
        target.write_bytes(source.read_bytes())
    C.write(DATABASE, designer())
    C.write(SPRITES, "".join(out) + "}\n")


def check():
    faults = []
    text = re.sub(r"#[^\n]*", "", "\n".join(p.read_bytes().decode("utf-8-sig", "replace") for p in (V.ROOT / "gfx/entities").glob("*.asset")))
    names, sprites = re.findall(r'name = "(\w+_entity)"', text), (V.ROOT / SPRITES).read_text(encoding="utf-8")
    for name, (_, wanted) in ENTITIES.items():
        old, new = L.model(name), L.model(name, f"_{MESH}.mesh")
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
    for target, source in french_icons():
        if not target.exists() or not source.exists() or target.read_bytes() != source.read_bytes():
            faults.append(f"Stale FRA ship texture: {target.name}")
    if (V.ROOT / DATABASE).read_text() != designer():
        faults.append("Ship designer pools differ from the expected choices or national defaults")
    hulls = set()
    for path in (V.ROOT / "common/units/equipment").glob("ship_hull_*.txt"):
        hulls.update(re.findall(r"^\t(\w+_\d+)\s*=\s*\{", path.read_text(encoding="utf-8-sig"), re.M))
    missing = hulls ^ {row[0] for row in choices()}
    if missing:
        faults.append(f"Ship designer equipment mismatch: {sorted(missing)}")
    grey_art = "".join((V.ROOT / "interface" / f).read_text(encoding="utf-8-sig")
                       for f in ("Technologies.gfx", "LOK_miscellaneous_icons.gfx"))
    for name, (_, wanted) in ENTITIES.items():
        faults += [f"{tag}_{n}_entity is not {scheme}" for tag, scheme in nations().items() for n in wanted
                   if f'name = "{tag}_{n}_entity" pdxmesh = "lok_{name}_{scheme}_mesh"' not in text]
        meshes = list(L.blocks(L.read(L.entity_file(name, ".gfx")), "pdxmesh"))
        for scheme in SCHEMES:
            if scheme == MESH:
                continue  # The shared mesh embeds the original dazzle texture.
            matches = [m for m in meshes if L.value(m, "name") == f"lok_{name}_{scheme}_mesh"]
            if len(matches) != 1 or L.value(matches[0], "texture_diffuse") != L.texture(name, scheme):
                faults.append(f"{name}: incorrect {scheme} texture override")
        faults += [f"{name}: no {scheme} texture" for scheme in SCHEMES if not L.model(name, f"_{scheme}.dds").exists()]
    for equipment, name, file, grey in choices():
        for colour, mesh in (("grey", ENTITIES[name][0]), *((s, f"lok_{name}_{s}_mesh") for s in SCHEMES)):
            entity = f"lok_{name}_{colour}_entity"
            if names.count(entity) != 1 or f'name = "{entity}" pdxmesh = "{mesh}"' not in text:
                faults.append(f"{equipment}: missing or incorrect {entity}")
        if not re.search(rf'name\s*=\s*"{grey}"\s*texturefile\s*=\s*"gfx/interface/technologies/{file}\.dds"', grey_art, re.I):
            faults.append(f"{equipment}: incorrect grey sprite {grey}")
        faults += [f"{equipment}: incorrect sprite {sprite(file, s)}" for s in SCHEMES
                   if sprites.count(f'name = "{sprite(file, s)}" textureFile = "{icon_name(file, s)}"') != 1]
    print("\n".join(faults) or f"Ship camouflage ok: {len(ENTITIES)} ships, {len(SCHEMES)} colours, {len(nations())} nations, {sprites.count('spriteType =')} icon names")
    return not faults


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stages", nargs="*", help="prepare, paint, render and sheet (the default), install, scripts or check")
    parser.add_argument("--only", nargs="+", choices=list(SHIPS), default=list(SHIPS))
    parser.add_argument("--schemes", nargs="+", choices=SCHEMES, default=SCHEMES)
    args = parser.parse_args()
    jobs = [(name, scheme) for scheme in args.schemes for name in args.only]
    stages = args.stages or ["prepare", "paint", "render", "sheet"]
    with ProcessPoolExecutor(min(V.WORKERS, 5)) as pool:
        if "prepare" in stages:
            for name in args.only:
                V.split(key(name))
            V.blender("unwrap", [key(n) for n in args.only])
            for line in pool.map(prepare, args.only):
                print(line, flush=True)
        if "paint" in stages:
            list(pool.map(paint, jobs))
    if "render" in stages:
        V.blender("render", {key(n): dict(mesh=str(V.CACHE / f"{key(n)}.mesh"), view=VIEW, idle=None) for n in args.only}, schemes=list(args.schemes))
    if "sheet" in stages:
        for scheme in args.schemes:
            sheet(args.only, scheme)
    if "install" in stages:
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(install_mesh, args.only))
            list(pool.map(install_texture, jobs))
            list(pool.map(lambda job: M.blender("render", "@".join(job)), jobs))
        for scheme in args.schemes:
            icons(args.only, scheme)
    if {"install", "scripts"} & set(stages):
        scripts()
    if {"install", "scripts", "check"} & set(stages):
        raise SystemExit(0 if check() else 1)


if __name__ == "__main__":
    main()
