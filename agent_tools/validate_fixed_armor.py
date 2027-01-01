"""Static checks for fixed tank production, research order and national artwork."""
from pathlib import Path
import re

import install_camo as camo

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


def entries(text):
    return {m[1]: " ".join(m[0].split()) for m in re.finditer(
        r"(?ms)^\t(\w+) = \{.*?^\t\}", re.sub(r"#.*", "", text))}


def check_tree():
    tech = entries(read("common/technologies/armor.txt"))
    nsb = entries(read("common/technologies/LOK_NSB_armor.txt"))
    projects = read("common/special_projects/projects/land_projects.txt")
    project = " ".join(projects.split("sp_land_walker_prototypes = {")[1].split("generic_prototype_rewards")[0].split())
    assert 'limit = { NOT = { has_dlc = "No Step Back" } }' in project
    assert "has_tech = construction2" in project
    assert 'limit = { has_dlc = "No Step Back" } tank_legged_locomotion' in project
    for kind in ("armor", "engine"):
        assert f"has_tech = lok_fixed_{kind}_1" in project and f"has_tech = {kind}_tech_1" in project
    gui = read("interface/countrytechtreeview.gui").split('name = "armour_folder"')[1].split('name = "nsb_armour_folder"')[0]
    # The small widget and its state backgrounds are resolved separately.
    gfx = read("interface/countrytechtreeview.gfx")
    for state in ("available", "unavailable", "researched", "currently_researching"):
        styles = []
        for folder in ("armour_folder", "nsb_armour_folder"):
            sprite = f"GFX_technology_{folder}_small_{state}_item_bg"
            matches = re.findall(r'(\w+)\s*=\s*\{\s*name\s*=\s*"' + sprite + r'"([^}]*)\}', gfx)
            assert len(matches) == 1, sprite
            kind, settings = matches[0]
            styles.append((kind, settings.split()))
        assert styles[0] == styles[1], state
    for kind in ("armor", "engine"):
        for tier in range(1, 5):
            assert "force_use_small_tech_layout = yes" in tech[f"lok_fixed_{kind}_{tier}"]
    assert "scout_mech" not in tech and "amphibious_tank" not in tech
    assert "scout_mech_tree" not in gui and "atomic_research_tree" not in gui
    # Amphibious tanks come from a project: the kit for the designer, battalions for both versions.
    assert "amphibious_tank_chassis" not in nsb and not any("amphibious_drive" in b for b in nsb.values())
    swim = " ".join(projects.split("sp_lok_amphibious_drive = {")[1].split("generic_prototype_rewards")[0].split())
    assert 'limit = { has_dlc = "No Step Back" } amphibious_drive' in swim and "has_tech = amphibious_mechanized_infantry_2" in swim
    for kind in ("armor", "engine"):
        assert f"has_tech = lok_fixed_{kind}_2" in swim and f"has_tech = {kind}_tech_2" in swim
    for size in ("light", "medium", "heavy"):
        assert f"has_tech = improved_{size}_tank " in swim and f"has_tech = improved_{size}_tank_chassis" in swim
    units = entries(read("common/units/amphibious_armor.txt"))
    assert set(units) == {f"amphibious_{size}_armor" for size in ("light", "medium", "heavy")}
    assert all("active = no" in b for b in units.values()) and all(u in swim for u in units)
    assert not re.search(r"atomic_research|nuclear_reactor|sp_lok_atomic|nuclear_miniaturization|modern_tank_", str(tech))
    assert len([b for b in tech.values() if "name = armour_folder" in b]) == 21
    for name, body in tech.items():
        for target in re.findall(r"leads_to_tech = (\w+)", body):
            assert target in tech, (name, target)
        if "name = armour_folder" in body:
            counterpart = name + "_chassis" if not name.startswith("lok_fixed_") else name[10:-1] + "tech_" + name[-1]
            for field in (r"position = \{[^}]+\}", r"start_year = \d+", r"research_cost = [\d.]+"):
                assert re.search(field, body)[0] == re.search(field, nsb[counterpart])[0], (name, field)
        if "sub_technologies" not in body:
            continue
        base = name.removesuffix("_tank")
        assert f"sub_technologies = {{ {base}_td {base}_art {base}_spaa }}" in body, name
        size = base.split("_")[-1]
        tier = re.search(r"tank_equipment_(\d)", body)[1]
        unlock = f"lok_{size}_walker_{tier}"
        # Research after the project, even in countries with a tank template.
        assert "on_research_complete_limit" not in body
        assert "is_special_project_completed = sp:sp_land_walker_prototypes" in body
        assert f"set_technology = {{ {unlock} = 1 popup = no }}" in body, name
        # Research before the project, including inherited tech.
        assert (f"limit = {{ has_tech = {name} NOT = {{ has_tech = {unlock} }} }} "
                f"set_technology = {{ {unlock} = 1 popup = no }}") in project, name
        assert "folder =" not in tech[unlock]
        assert f"enable_equipments = {{ {size}_mech_equipment_{tier} }}" in tech[unlock]
        assert f"enable_subunits = {{ {size}_mech }}" in tech[unlock]
        unlock = f"lok_{size}_amphibious_{tier}"
        assert "is_special_project_completed = sp:sp_lok_amphibious_drive" in body
        assert f"set_technology = {{ {unlock} = 1 popup = no }}" in body, name
        assert (f"limit = {{ has_tech = {name} NOT = {{ has_tech = {unlock} }} }} "
                f"set_technology = {{ {unlock} = 1 popup = no }}") in swim, name
        assert "folder =" not in tech[unlock]
        assert f"enable_equipments = {{ {size}_tank_amphibious_equipment_{tier} }}" in tech[unlock]
        assert f"enable_subunits = {{ amphibious_{size}_armor }}" in tech[unlock]
    assert sum("sub_technologies" in b for b in tech.values()) == 12
    atomic = projects.split("sp_lok_atomic_tank = {")[1].split("generic_prototype_rewards")[0]
    fixed = re.search(r'enable_equipments\s*=\s*\{\s*limit\s*=\s*\{\s*NOT\s*=\s*\{\s*has_dlc = "No Step Back"\s*\}\s*\}([^}]+)', atomic)[1]
    assert "sp:sp_lok_atomic_engines" in atomic
    return tech, set(fixed.split())


def main():
    tech, atomic = check_tree()
    equipment = entries(read("common/units/equipment/x_tank_chassis.txt").split("\nequipments = {")[1])
    equipment.update(entries(read("common/units/equipment/z_mechs.txt")))
    enums = set(read("common/script_enums.txt").split())
    fixed = list(camo.fixed_armor())
    assert len(set(e for e, *_ in fixed)) == len(fixed) == 78
    assert atomic == {e for e, _, v, _ in fixed if v.startswith("atomic_")}
    for eq, name, vehicle, tier in fixed:
        body = equipment[eq]
        assert eq in enums, eq
        for field in ("is_frame = no", "module_slots = none", "is_buildable = yes"):
            assert field in body, (eq, field)
        if name:
            assert f"enable_equipments = {{ {eq} }}" in tech[name], name
            assert "year = " + re.search(r"start_year = (\d+)", tech[name])[1] + " " in body, eq
        if eq not in atomic:
            assert "fissiles" not in body
        if eq.endswith("_4"):
            assert f"parent = {eq[:-1]}3" in body, eq
    for tag in ("PER", "ROQ", "NMI"):
        history = read(next((ROOT / "history/countries").glob(tag + " - *.txt")))
        assert "medium_mech_1 =" not in history
        assert "lok_medium_walker_1 = 1" in history and "lok_light_walker_1 = 1" in history
        assert history.count("project = sp:sp_land_walker_prototypes") == 2

    sprites = {}
    for path in (ROOT / "interface").glob("*.gfx"):
        for key, path_name in re.findall(r'name\s*=\s*"([^"]+)"\s*texturefile\s*=\s*"([^"]+)"', read(path), re.I):
            sprites.setdefault(key, []).append(path_name)
    db = "gfx/interface/equipmentdesigner/graphic_db/"
    defaults = read(db + "00_tank_icons.txt").split("\n}")[0]
    countries = dict(re.findall(r"(?ms)^(\w+) = \{\n(.*?)^\}", read(db + "01_lok_vehicle_camo.txt")))
    groups = {"": "woodland", **{tag: scheme for scheme, tags in camo.NATIONS.items() for tag in tags.split()}}
    for tag, scheme in groups.items():
        rows = (countries[tag] if tag else defaults).splitlines()
        for eq, name, vehicle, tier in fixed:
            expected = camo.icon_file(vehicle, tier, scheme)
            assert (ROOT / expected).is_file(), expected
            for key in filter(None, (eq, name)):
                sprite = "GFX_" + (tag + "_" if tag else "") + key + "_medium"
                assert sprites.get(sprite) == [expected], (sprite, sprites.get(sprite))
            row = (f"\t{eq} = {{ {camo.pools(vehicle, tier, [scheme], 101)} }}" if tag
                   else camo.default_line(eq, vehicle, tier))
            assert rows.count(row) == 1, (tag, eq)
    print(f"Fixed armor OK: 21 nodes, 36 variants, 12 walker pairs, 12 amphibious pairs, {len(fixed)} equipment IDs, "
          f"{len(groups)-1} country overrides and woodland defaults.")


if __name__ == "__main__":
    main()
