"""Install the exoskeletons, power armor and power motorized made by power_armor.py.

    python agent_tools/power_armor.py extract fit paint shape   # after changing the models
    python agent_tools/install_power_armor.py                   # meshes, textures and entities
    python agent_tools/install_power_armor.py entities          # only the text files, after changing a nation's look or colour

The exoskeleton meshes contain the installed soldiers. Run this again after install_camo.py has changed a soldier.
Tiers I and II (visual_level 0 and 1) wear the exoskeleton, III and IV (2 and 3) the power armor.
"""
import argparse
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import install_camo as M
import power_armor as A
import soldier_parts as P
import unit_layout as L
import vehicle_camo as V

TOOL = "install_power_armor.py"
# Look: soldier mesh, frame of power_armor.py, colour, and the mesh block and entity to copy.
LOOKS = {
    "generic": ("lok_generic_infantry", "generic", "woodland", "generic_western_european_mg_infantry_mesh", "infantry_2_entity"),
    "solakean": ("lok_solakean_infantry", "solakean", "woodland", "solakean_infantry_mesh", "solakean_infantry_2_entity"),
    "katzen": ("lok_katzen_infantry", "katzen", "woodland", "katzen_infantry_mesh", "katzen_infantry_2_entity"),
    "katzen_grey": ("lok_katzen_infantry", "katzen", "grey", "katzen_grey_infantry_mesh", "katzen_grey_infantry_2_entity"),
    "katzen_pickelhaube": ("lok_katzen_pickelhaube_infantry", "pickelhaube", "imperial", "katzen_pickelhaube_infantry_mesh", "katzen_pickelhaube_infantry_2_entity"),
    "loxian": ("lok_loxian_infantry", "loxian", "woodland", "loxian_infantry_mesh", "loxian_infantry_entity"),
    "sobaki": ("lok_sobaki_infantry", "sobaki", "woodland", "sobaki_infantry_mesh", "sobaki_infantry_entity"),
    "roqualian": ("lok_roqualian_infantry", "roqualian", "grey", "roqualian_infantry_mesh", "roqualian_infantry_entity"),
}
GENERIC = L.UNITS / "infantry_human/lok_generic_infantry.mesh"
EXO, ARMOR_FOLDER = L.UNITS / "exoskeleton", L.UNITS / "power_armor"
ARMOR = ("woodland", "grey", "imperial")
CLIMATE = {"": None, "_desert": "desert", "_snow": "tundra"}


def bone_numbers(data):
    """Name and number of each bone in a mesh file."""
    out = {}
    for m in re.finditer(rb"\[\[\[(\w+)\0!\x02ixi\x01\0\0\0(....)", data[data.index(b"skeleton\0"):], re.S):
        out[m[1].decode()] = int.from_bytes(m[2], "little")
    return out


def gear(name, data):
    """Vertex arrays in the game's axes, with the winding and tangent rule of the soldier in data."""
    a = dict(np.load(A.CACHE / f"{name}_shape.npz"))
    number = bone_numbers(data)
    order = np.argsort(-a["weight"], 1)[:, :4]
    w = np.take_along_axis(a["weight"], order, 1)
    w /= w.sum(1, keepdims=True)
    ix = np.where(w > 0, np.array([number[str(b)] for b in a["bones"]])[order], -1)
    rows = np.hstack([a["p"][:, [0, 2, 1]], a["n"][:, [0, 2, 1]], a["uv"], ix, w]).round(5)
    rows, corner = np.unique(rows, axis=0, return_inverse=True)
    tri = corner.reshape(-1, 3)
    part = dict(p=rows[:, :3], n=P.unit(rows[:, 3:6]), u0=rows[:, 6:8], tri=tri[(tri != tri[:, [1, 2, 0]]).all(1)])
    source = V.read_mesh(GENERIC)[1]
    way = P.winding(source)
    rule = np.sign((P.mirrored(source) * source["ta"][source["tri"][:, 0], 3]).sum())
    part = P.finish(part, -1 if P.winding(part) != way else 1, rule)
    part["ix"], part["w"] = rows[:, 8:12].astype(int), rows[:, 12:]
    return {k: np.ascontiguousarray(v).astype("<i4" if k in ("tri", "ix") else "<f4") for k, v in part.items()}


def dds(source, target, *more):
    subprocess.run(["magick", str(source), *more, str(target)], check=True)


def textures():
    diffuse = ["-define", "dds:compression=dxt1", "-define", "dds:mipmaps=10"]
    jobs = []
    for name, scheme in sorted({("roqualian" if look == "roqualian" else spec[2], spec[2]) for look, spec in LOOKS.items()}):
        for suffix, climate in CLIMATE.items():
            if name != "roqualian" or not climate:  # Their uniform has no climate versions either.
                jobs.append((A.CACHE / f"exoskeleton_{climate or scheme}.png", EXO / f"lok_exoskeleton_{name}_diffuse{suffix}.dds", *diffuse))
    for scheme in ARMOR:
        jobs += [(A.CACHE / f"heavy_soldier_{climate or scheme}.png", ARMOR_FOLDER / f"lok_power_armor_{scheme}_diffuse{suffix}.dds", *diffuse) for suffix, climate in CLIMATE.items()]
    for source, name in (("exoskeleton", "exoskeleton"), ("heavy_soldier", "power_armor")):
        jobs.append((A.CACHE / f"{source}_specular.png", L.UNITS / name / f"lok_{name}_specular.dds", "-resize", "512x512", "-define", "dds:compression=dxt5", "-define", "dds:mipmaps=9"))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda job: dds(*job), jobs))
    print(len(jobs), "textures")


def meshes():
    for look, (soldier, frame, scheme, *_) in LOOKS.items():
        if look == "katzen_grey":  # The Katzen mesh with other textures.
            continue
        data = (L.UNITS / L.unit(look) / f"{soldier}.mesh").read_bytes()
        part = gear(f"exoskeleton_{frame}", data)
        texture = "roqualian" if look == "roqualian" else scheme
        out = P.add_part(data, part, {"diff": f"lok_exoskeleton_{texture}_diffuse.dds", "n": "fleet_normal.dds", "spec": "lok_exoskeleton_specular.dds"})
        (EXO / f"lok_exoskeleton_{look}.mesh").write_bytes(out)
        print(f"lok_exoskeleton_{look}: {len(part['p'])} corners, {len(part['tri'])} triangles added")
    data = (GENERIC).read_bytes()
    part = gear("heavy_soldier", data)
    part |= {"min": part["p"].min(0), "max": part["p"].max(0)}
    path = ARMOR_FOLDER / "lok_power_armor.mesh"
    V.write_mesh(path, data, part, "lok_power_armor_woodland_diffuse.dds")
    path.write_bytes(P.restore(path.read_bytes(), {"spec": b"lok_power_armor_specular.dds\0"}))
    print(f"lok_power_armor: {len(part['p'])} corners, {len(part['tri'])} triangles")


def nations():
    """The look of each nation's infantry. Nations that are missing here use the generic soldier."""
    out = {}
    for name in M.SOLDIER_FILES:
        text = (M.ROOT / "gfx/entities" / name).read_text(encoding="utf-8")
        for look, tag in re.findall(r'clone = "(\w+?)_infantry(?:_1)?_entity"\s*name = "([A-Z]{3})_infantry_1_entity"', text):
            out[tag] = look
    out |= {tag: look for look, tags in M.NEW_SOLDIERS.items() for tag in tags.split()}
    assert set(out.values()) <= set(LOOKS), set(out.values()) - set(LOOKS)
    return out


def entities():
    text = L.text(".gfx", skip=TOOL)
    blocks, out = [], []
    grey = {f"{a}_diffuse.dds": f"{b}_diffuse.dds" for a, b in (("lok_katzen_infantry", "lok_katzen_grey_infantry"), ("lok_exoskeleton_woodland", "lok_exoskeleton_grey"))}
    for look, (_, _, scheme, mesh, entity) in LOOKS.items():
        path = L.path("exoskeleton", f"lok_exoskeleton_{look.removesuffix('_grey')}.mesh")
        blocks.append(M.mesh_variant(mesh, f"lok_exoskeleton_{look}_mesh", path, text, grey if look == "katzen_grey" else None))
        out.append(M.clone(entity, f"lok_exoskeleton_{look}_entity", f"lok_exoskeleton_{look}_mesh"))
    for scheme in ARMOR:
        blocks.append(M.mesh_variant(LOOKS["generic"][3], f"lok_power_armor_{scheme}_mesh", L.path("power_armor", "lok_power_armor.mesh"), text,
                                     {} if scheme == "woodland" else {"lok_power_armor_woodland_diffuse.dds": f"lok_power_armor_{scheme}_diffuse.dds"}))
        out.append(M.armed("infantry_2_entity", f"lok_power_armor_{scheme}_entity", "coilgun", f"lok_power_armor_{scheme}_mesh"))
    # Roqualians keep their own guns.
    out.append(M.clone(LOOKS["roqualian"][4], "lok_power_armor_roqualian_entity", "lok_power_armor_grey_mesh"))

    looks = nations()
    out.append("\n# The numbers are the visual_level of the equipment. The plain names are for the technology window and as a fallback.\n")
    for tag in ["", *sorted({*looks, *M.SPECIES, *" ".join(M.NATIONS.values()).split()})]:
        look, prefix = looks.get(tag, "generic"), f"{tag}_" if tag else ""
        exo = f"lok_exoskeleton_{look}_entity"
        if tag in M.SPECIES:
            exo = M.fitted_soldier(tag, "" if M.SPECIES[tag] in M.GIANTS else "exoskeleton")
        armor = f"lok_power_armor_{'roqualian' if look == 'roqualian' else LOOKS[look][2]}_entity"
        if M.SPECIES.get(tag) in M.NO_ARMOR:
            armor = M.fitted_soldier(tag, "coilgun")
        for level, soldier in (("", exo), ("0_", exo), ("1_", exo), ("2_", armor), ("3_", armor)):
            if tag in looks or tag in M.SPECIES or not tag:
                out.append(M.clone(soldier, f"{prefix}power_infantry_{level}entity"))
            if soldier == exo and M.SPECIES.get(tag) in M.GIANTS:
                soldier = M.fitted_soldier(tag, "motorized")
            elif M.SPECIES.get(tag) in M.NO_ARMOR:
                soldier = M.fitted_soldier(tag, "transport_coilgun")
            out.append(M.clone("motorized_entity", f"{prefix}power_motorized_{level}entity", attach=[("infantry", soldier)] + M.carried(tag, "motorized")))
    L.install(TOOL, "\n".join(blocks), "".join(out))
    print(len(looks.keys() | M.SPECIES.keys()), "nations with their own soldiers,", len(out), "entities")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stages", nargs="*", default=["textures", "meshes", "entities"])
    for stage in parser.parse_args().stages:
        {"textures": textures, "meshes": meshes, "entities": entities}[stage]()


if __name__ == "__main__":
    main()
