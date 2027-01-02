"""Where unit models live, and how the install tools write them. See unit_layout.md.

    python agent_tools/unit_layout.py          check the layout
    python agent_tools/unit_layout.py redirect write the base game's mesh lists again after a game update

One folder per unit in gfx/models/units, one z_lok_<unit>.gfx and .asset per unit in gfx/entities.
One mesh serves every colour. The colours are texture settings in the .gfx file.
"""
import os
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = Path(os.environ.get("HOI4_ROOT", "C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV"))
MODELS = "gfx/models/units/"
UNITS, ENTITIES = ROOT / MODELS, ROOT / "gfx/entities"
SOURCES = ROOT / "agent_tools/model_sources"  # Unpainted originals that the paint tools start from.

# Folder of each vehicle, plane and ship of the paint tools whose name differs from its unit.
UNIT = {
    "himars": "rocket_artillery", "armored_car_missile": "armored_car_at",
    "a10": "close_air_support", "f16": "fighter", "f15c": "heavy_fighter", "b1": "tactical_bomber", "b52": "strategic_bomber",
    "viking": "naval_bomber", "c17": "transport_plane", "mig31": "interceptor", "f111": "medium_bomber", "zvezda": "atomic_airframe", "apache": "attack_helicopter", "chinook": "transport_helicopter",
    "missouri": "battleship", "new_hampshire": "super_heavy_battleship", "cvgn90": "battlecarrier", "shtorm": "supercarrier", "tk17": "ballistic_submarine",
}
# Soldier looks and their folder.
SOLDIERS = {"katzen": "infantry_katzen", "katzen_grey": "infantry_katzen", "katzen_pickelhaube": "infantry_katzen", "loxian": "infantry_loxian",
            "sobaki": "infantry_sobaki", "roqualian": "infantry_roqualian", "solakean": "infantry_human", "generic": "infantry_human"}
FOLDERS = """aerocar amphibious_mechanized anti_air armored_blimp_carrier armored_car armored_car_at armored_train armored_train_wagon artillery assault_mech atomic_mech atomic_spg atomic_tank
atomic_thermobaric atomic_airframe attack_helicopter ballistic_submarine battlecarrier battleship carrier close_air_support destroyer diesel_train electric_train em_howitzer em_spg exoskeleton fighter heavy_cruiser heavy_fighter
heavy_amphibious heavy_mech heavy_spg heavy_tank heavy_thermobaric infantry_axolin infantry_human infantry_kapybara infantry_katzen infantry_kronk infantry_loutrien infantry_loxian infantry_macaquian infantry_mole infantry_nekeox infantry_platypus infantry_procione infantry_puffian infantry_roqualian infantry_sobaki infantry_solakatzen infantry_vasmar infantry_yinjite landcruiser light_cruiser light_mech
interceptor medium_bomber light_amphibious light_spaa light_spg light_tank light_thermobaric mechanized medium_amphibious medium_spaa medium_spg medium_tank medium_thermobaric motorized naval_bomber paluush_firemaster paluush_spearman
power_armor rail_missile railway_gun riesigerkatzenpanzer rocket_artillery strategic_bomber submarine super_heavy_battleship super_heavy_mech supercarrier tactical_bomber thundermaster train
transport_helicopter transport_plane weapons""".split()
SHARED = "shared_textures"  # The engine finds textures by file name, so one copy serves every folder.
# Later file names are read later, and a clone must come after its source. Exoskeletons clone the infantry.
PREFIX = {"exoskeleton": "zz_lok_"}
# Units of the entities that only clone a base game entity, by the end of their name.
KINDS = [(r"power_motorized(_\d)?", "power_armor"), ("motorized", "motorized"), ("mechanized", "mechanized"), ("artillery(_gun)?", "artillery"),
         ("anti_air", "anti_air"), (r"infantry(_\d)?", "infantry_human"), (r"anti_tank(_\d)?", "infantry_human"), ("helicopter_brigade", "transport_helicopter"),
         ("light_armor", "light_tank"), ("medium_armor", "medium_tank"), ("heavy_armor", "heavy_tank")]
# Base game mesh lists whose models are ours: mesh path in the game, and our unit and file.
REDIRECT = {
    "ships.gfx": {f"ships/generic_{n}": (n, f"lok_{n}") for n in ("battleship", "super_heavy_battleship", "carrier", "destroyer", "light_cruiser", "heavy_cruiser", "submarine")},
    "infantry.gfx": {"western_european_infantry": ("infantry_human", "lok_generic_infantry")},
}
BATTLESHIP_CLIPS = ("idle", "attack", "defend", "death")  # Its turrets stand elsewhere, so it has its own.


def packs():
    return [GAME, *sorted(GAME.glob("dlc/*")), *sorted(GAME.glob("integrated_dlc/*"))]


def unit(name):
    return UNIT.get(name, SOLDIERS.get(name, name))


def path(unit_name, file):
    """Path from the mod folder, with forward slashes."""
    assert unit_name in FOLDERS or unit_name == SHARED, unit_name
    return f"{MODELS}{unit_name}/{file}"


def model(name, ending=".mesh"):
    """Full path of a unit's main mesh, or of lok_<unit><ending>."""
    return ROOT / path(unit(name), f"lok_{unit(name)}{ending}")


def texture(name, colour):
    """File name of a painted vehicle or plane texture. Never use a name that ends in _snow."""
    return f"lok_{unit(name)}_{colour}.dds"


# --- Mesh files ---------------------------------------------------------------------------

def walk(data):
    """Every section (depth, name) and property (start, end, name, kind, payload, count) in order."""
    at = 4
    while at < len(data):
        if data[at] == ord("["):
            depth = at
            while data[at] == ord("["):
                at += 1
            end = data.index(b"\0", at)
            yield at - depth, data[at:end].decode("latin1")
            at = end + 1
            continue
        if data[at] != ord("!"):
            raise ValueError(f"Unexpected byte at {at}")
        start, length = at, data[at + 1]
        name, kind = data[at + 2:at + 2 + length].decode("latin1"), chr(data[at + 2 + length])
        at += 3 + length
        count, = struct.unpack_from("<I", data, at)
        at += 4
        payload = at
        for _ in range(count if kind == "s" else 0):
            at += 4 + struct.unpack_from("<I", data, at)[0]
        if kind != "s":
            at += 4 * count
        yield start, at, name, kind, payload, count


def textures_at(data):
    """(start, end, slot, file, shape, index) of each texture name. Slots are diff, n and spec."""
    stack, seen = [], {}
    for item in walk(data):
        if len(item) == 2:
            depth, name = item
            stack = stack[:depth - 1] + [name]
            if depth == 3 and name == "mesh":
                seen[stack[1]] = seen.get(stack[1], -1) + 1
            continue
        start, end, name, kind, payload, count = item
        if stack[-1:] == ["material"] and kind == "s" and name in ("diff", "n", "spec") and count == 1:
            size, = struct.unpack_from("<I", data, payload)
            yield start, end, name, data[payload + 4:payload + 4 + size].rstrip(b"\0").decode("latin1"), stack[1], seen[stack[1]]


def materials(data):
    """[(shape, index, {slot: file, "shader": name})] in file order. The names are those of meshsettings."""
    stack, seen, out = [], {}, []
    for item in walk(data):
        if len(item) == 2:
            depth, name = item
            stack = stack[:depth - 1] + [name]
            if depth == 3 and name == "mesh":
                seen[stack[1]] = seen.get(stack[1], -1) + 1
            if name == "material":
                out.append((stack[1], seen[stack[1]], {}))
            continue
        _, _, name, kind, payload, count = item
        if stack[-1:] == ["material"] and kind == "s" and count == 1:
            size, = struct.unpack_from("<I", data, payload)
            out[-1][2][name] = data[payload + 4:payload + 4 + size].rstrip(b"\0").decode("latin1")
    return out


def retexture(data, names):
    """Rename textures: names maps an old file name to a new one."""
    out, last = bytearray(), 0
    for start, end, slot, file, *_ in textures_at(data):
        if file in names:
            text = names[file].encode() + b"\0"
            out += data[last:start] + b"!" + bytes([len(slot)]) + slot.encode() + b"s" + struct.pack("<II", 1, len(text)) + text
            last = end
    return bytes(out + data[last:])


# --- Script text --------------------------------------------------------------------------

def read(file):
    return file.read_bytes().decode("utf-8-sig", "replace").replace("\r\n", "\n")


def write(file, text):
    file.write_bytes(text.replace("\r\n", "\n").replace("\n", "\r\n").encode())


def uncomment(text):
    return re.sub(r"#[^\n]*", "", text)


def blocks(text, key):
    """Each 'key = { ... }' as text, at any depth."""
    for match in re.finditer(rf"(?<!\w){key}\s*=\s*\{{", text):
        depth = 0
        for end in range(match.end() - 1, len(text)):
            depth += (text[end] == "{") - (text[end] == "}")
            if not depth:
                break
        yield text[match.start():end + 1]


def value(text, key):
    match = re.search(rf'(?<!\w){key}\s*=\s*(?:"([^"]*)"|([^\s{{}}"]+))', text)
    return (match[1] if match[1] is not None else match[2]) if match else None


def head(entity):
    """An entity without its states, attachments and other blocks."""
    inner, out, depth = entity[entity.index("{") + 1:-1], [], 0
    for char in inner:
        depth += char == "{"
        if not depth:
            out.append(char)
        depth -= char == "}"
    return re.sub(r"\w+\s*=\s*\}", "", "".join(out))


def colours(mesh, changes):
    """The meshsettings that give a mesh other textures: changes maps an old file name to a new one."""
    out = []
    for shape, index, slots in materials(mesh.read_bytes()):
        if not set(slots.values()) & set(changes):
            continue
        out.append(f'\n\t\tmeshsettings = {{\n\t\t\tname = "{shape}"\n\t\t\tindex = {index}\n')
        for slot, field in (("diff", "texture_diffuse"), ("n", "texture_normal"), ("spec", "texture_specular"), ("shader", "shader")):
            if slot in slots:
                out.append(f'\t\t\t{field} = "{changes.get(slots[slot], slots[slot])}"\n')
        out.append("\t\t}")
    assert out, f"{mesh.name} has none of {sorted(changes)}"
    return "".join(out)


# --- Entity files -------------------------------------------------------------------------

def entity_file(unit_name, suffix):
    return ENTITIES / f"{PREFIX.get(unit_name, 'z_lok_')}{unit_name}{suffix}"


def marks(tool):
    return f"# Generated by agent_tools/{tool}. Edit its tables and run it again.\n", f"# End of {tool}\n"


def without(text, tool):
    """A file's text without the part this tool wrote."""
    first, last = marks(tool)
    return re.sub(r"\n*" + re.escape(first) + r".*?" + re.escape(last), "\n", text, flags=re.S)


def text(suffix, skip=None):
    """All entity files of one kind, without the part of the tool named by skip. Files that a tool wrote whole count too."""
    return "\n".join(without(read(p), skip) if skip else read(p) for p in sorted(ENTITIES.glob(f"*{suffix}"), key=lambda p: p.name.lower()))


def generated(tool, suffix):
    """Everything one tool wrote."""
    first, last = marks(tool)
    return "\n".join(m for name in FOLDERS if entity_file(name, suffix).exists()
                     for m in re.findall(re.escape(first) + r"(.*?)" + re.escape(last), read(entity_file(name, suffix)), re.S))


def owners(meshes, entities, known, meshes_known):
    """Sort generated blocks by unit: by mesh, else by the unit of the entity they clone, else by name."""
    out = {}
    for block in meshes:
        name, file = value(block, "name"), value(block, "file")
        meshes_known[name] = file.split(MODELS)[1].split("/")[0]
        out.setdefault((meshes_known[name], ".gfx"), []).append(block)
    for block in entities:
        top = head(block)
        name, mesh, source = value(top, "name"), value(top, "pdxmesh"), value(top, "clone")
        owner = meshes_known.get(mesh) or known.get(source)
        if owner not in FOLDERS:
            stem = re.sub(r"_entity(_desert|_snow)?$", "", name)
            owner = next((u for pattern, u in KINDS if re.search(rf"(?:^|_){pattern}$", stem)), None)
        assert owner in FOLDERS, f"No unit for {name}. Add it to KINDS in unit_layout.py."
        known[name] = owner
        out.setdefault((owner, ".asset"), []).append(block)
    return out


def shown(block):
    """The materials a pdxmesh block ends up with: its mesh's own, changed by its meshsettings."""
    file = ROOT / (value(block, "file") or "")
    if not file.is_file():
        return []
    slots = {(shape, i): dict(names) for shape, i, names in materials(file.read_bytes())}
    for setting in blocks(block, "meshsettings"):
        place = slots.setdefault((value(setting, "name"), int(value(setting, "index") or 0)), {})
        place.update({slot: value(setting, field) for field, slot in (("texture_diffuse", "diff"), ("texture_normal", "n"), ("texture_specular", "spec")) if value(setting, field)})
    return list(slots.values())


def dds_files():
    """Our textures by name."""
    return {p.name: p for p in UNITS.rglob("*.dds")}


def index(skip=None):
    """Unit of each mesh name and each entity in the unit files."""
    meshes, known = {}, {}
    for block in blocks(uncomment(text(".gfx", skip)), "pdxmesh"):
        file = value(block, "file") or ""
        if file.startswith(MODELS) and "/" in file[len(MODELS):]:
            meshes[value(block, "name")] = file[len(MODELS):].split("/")[0]
    for name in FOLDERS:
        file = entity_file(name, ".asset")
        if file.exists():
            for block in blocks(uncomment(without(read(file), skip) if skip else read(file)), "entity"):
                known[value(head(block), "name")] = name
    return meshes, known


def install(tool, meshes, entities):
    """Replace everything this tool wrote. meshes and entities are texts with pdxmesh and entity blocks."""
    meshes_known, known = index(tool)
    parts = owners(list(blocks(meshes, "pdxmesh")), list(blocks(uncomment(entities), "entity")), known, meshes_known)
    first, last = marks(tool)
    for name in FOLDERS:
        for suffix in (".gfx", ".asset"):
            file = entity_file(name, suffix)
            old = read(file) if file.exists() else ""
            body = without(old, tool).rstrip("\n")
            new = parts.get((name, suffix))
            if new:
                inside = "objectTypes = {\n" + "".join(f"\t{b}\n" for b in new) + "}\n" if suffix == ".gfx" else "".join(b + "\n" for b in new)
                body = f"{body}\n\n{first}{inside}{last}".lstrip("\n")
            elif body:
                body += "\n"
            if body.strip() and body != old:
                write(file, body)
            elif not body.strip() and file.exists():
                file.unlink()


def redirect():
    """Copies of the base game's mesh lists that point at our folders. A mod file replaces the game's by name."""
    for name, places in REDIRECT.items():
        out = read(GAME / "gfx/entities" / name)
        for old, (unit_name, file) in places.items():
            count = out.count(f'"{MODELS}{old}.mesh"')
            assert count, f"{name} no longer has {old}"
            out = out.replace(f'"{MODELS}{old}.mesh"', f'"{path(unit_name, file + ".mesh")}"')
        if name == "ships.gfx":
            block = next(b for b in blocks(out, "pdxmesh") if value(b, "name") == "generic_battleship_mesh")
            new = re.sub(rf'"generic_battleship_({"|".join(BATTLESHIP_CLIPS)})_animation"', r'"lok_battleship_\1_animation"', block)
            out = out.replace(block, new)
        write(ENTITIES / name, "# Base game file with our models. Generated by agent_tools/unit_layout.py redirect.\n" + out)


# --- Check --------------------------------------------------------------------------------

def trains():
    """The game reads the train files from top to bottom, and logs an error for each tag that the mod lacks."""
    tags = set(re.findall(r"(?m)^\s*([A-Z0-9]{3})\s*=", "\n".join(read(p) for p in (ROOT / "common/country_tags").glob("*.txt"))))
    for file in sorted((ROOT / "gfx/train_gfx_database").glob("*.txt")):
        wagons = set()
        for number, line in enumerate(uncomment(read(file)).split("\n"), 1):
            if match := re.match(r"\s*entity\s*=\s*(\w+)", line):
                wagons.add(match[1])
            elif (match := re.match(r"\s+(?:wagon_\w+\s*=\s*)?(\w+_entity)\s*$", line)) and match[1] not in wagons:
                yield f"{file.name}:{number}: {match[1]} has no wagon_data above it"
            elif (match := re.match(r"([A-Z0-9]{3})\s*=", line)) and match[1] not in tags:
                yield f"{file.name}:{number}: no country {match[1]}"


def check():
    faults, textures = list(trains()), {}
    game = {p.name.lower() for base in packs() for p in (base / "gfx/models").rglob("*.dds")}
    for file in (ROOT / "gfx/models").rglob("*.dds"):
        if file.name.lower() in textures:
            faults.append(f"{file.name} exists twice. The game finds textures by name.")
        textures[file.name.lower()] = file
        if file.is_relative_to(UNITS) and file.name.lower() in game and not any(
                (base / file.relative_to(ROOT)).is_file() for base in packs()):
            faults.append(f"{file.name} duplicates a game texture at another path")
    loose = [p.name for p in UNITS.iterdir() if p.is_file()]
    faults += [f"{n} is not in a unit folder" for n in loose]
    faults += [f"unknown folder {p.name}, add it to FOLDERS" for p in UNITS.iterdir() if p.is_dir() and p.name not in (*FOLDERS, SHARED)]
    every = uncomment(text(".gfx"))
    files, used, clips = {value(b, "file") for b in blocks(every, "pdxmesh")}, set(), {}
    for block in blocks(every, "pdxmesh"):
        file = value(block, "file") or ""
        if file.startswith(MODELS) and "/lok_" in file and not (ROOT / file).exists():
            faults.append(f"{value(block, 'name')}: no file {file}")
        if (ROOT / file).is_file():
            shapes = {(s, i) for s, i, _ in materials((ROOT / file).read_bytes())}
            for setting in blocks(block, "meshsettings"):
                if (value(setting, "name"), int(value(setting, "index"))) not in shapes:
                    faults.append(f"{value(block, 'name')}: {file} has no shape {value(setting, 'name')} {value(setting, 'index')}")
        used |= {t.lower() for t in re.findall(r'texture_\w+\s*=\s*"([^"]+)"', block)}
    for mesh in UNITS.rglob("*.mesh"):
        if mesh.relative_to(ROOT).as_posix() not in files:
            faults.append(f"{mesh.relative_to(UNITS).as_posix()} is not used")
        used |= {file.lower() for *_, file, _, _ in textures_at(mesh.read_bytes())}
    for name in used:
        if name not in textures and name not in game:
            faults.append(f"no texture {name}")
    for file in UNITS.rglob("*.dds"):
        if file.name.lower() not in used and re.sub(r"_(desert|snow)\.dds$", ".dds", file.name.lower()) not in used:
            faults.append(f"{file.relative_to(UNITS).as_posix()} is not used")
    for asset in UNITS.rglob("*.asset"):
        for block in blocks(uncomment(read(asset)), "animation"):
            clips[value(block, "name")] = asset.parent / value(block, "file")
    faults += [f"clip {n}: no file {p.name}" for n, p in clips.items() if not p.exists()]
    faults += [f"{p.relative_to(UNITS).as_posix()} is not used" for p in UNITS.rglob("*.anim") if p not in clips.values()]
    faults += [f"clip {n} is not used" for n in clips if f'"{n}"' not in every]
    for name in (*FOLDERS, SHARED):
        folder = UNITS / name
        if not folder.is_dir():
            faults.append(f"no folder {name}")
        elif not (folder / "credits.txt").exists():
            faults.append(f"{name} has no credits.txt")
    size = sum(p.stat().st_size for p in UNITS.rglob("*") if p.is_file())
    print("\n".join(faults) or f"Layout ok: {len(FOLDERS)} units, {sum(p.is_file() for p in UNITS.rglob('*'))} files, {size / 1e6:.0f} MB")
    return not faults


if __name__ == "__main__":
    if "redirect" in sys.argv:
        redirect()
    sys.exit(0 if check() else 1)
