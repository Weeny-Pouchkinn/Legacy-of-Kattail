"""Static regression checks for LoK designer aviation, run from the mod root."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return re.sub(r'#.*', '', (ROOT / path).read_text(encoding="utf-8-sig"))


def block(text, key):
    start = re.search(r'(?<!\w)' + re.escape(key) + r'\s*=\s*\{', text)
    assert start, key
    depth = 1
    for token in re.finditer(r'[{}]', text[start.end():]):
        depth += 1 if token[0] == '{' else -1
        if not depth:
            return text[start.end():start.end() + token.start()]
    raise ValueError(key)


def value(text, key):
    result = re.search(r'\b' + key + r'\s*=\s*([-\w.]+)', text)
    assert result, key
    return result[1]


def check_tree(tech):
    gui = read("interface/countrytechtreeview.gui").split('name = "bba_air_techs_folder"')[1].split('name = "industry_folder"')[0]
    tech += read("common/technologies/air_techs.txt")
    coords = {}
    owner = {}
    for key, x, y, wide, dx, dy in re.findall(
            r'name = "(\w+)_tree"\s+position = \{ x = (\d+) y = (\d+) \}\s+size = \{ width = (\d+)[^}]*\}\s+slotsize = \{ width = (\d+) height = (\d+)', gui):
        pending = [key]
        while pending:
            name = pending.pop()
            assert owner.setdefault(name, key) == key, (name, key, owner[name])
            if name in coords:
                continue
            body = block(tech, name)
            point = re.search(r'name = bba_air_techs_folder\s+position = \{ x = (-?\d+) y = (\d+)', body)
            assert point, name
            # An UP grid is centred in its box, so half the box width counts.
            coords[name] = (int(x) + int(wide) // 2 + int(dx)*int(point[1]), int(y) + int(dy)*int(point[2]))
            pending.extend(re.findall(r'leads_to_tech = (\w+)', body))
    assert len(coords) == tech.count('name = bba_air_techs_folder'), len(coords)
    def bounds(name):
        x, y = coords[name]
        # The full tech item starts 60 pixels left of the grid anchor.
        if "enable_equipments =" in block(tech, name):
            return x - 60, x + 123, y, y + 84
        return x, x + 72, y, y + 72

    for k in coords:
        left, right, top, bottom = bounds(k)
        for other in coords:
            if k == other:
                continue
            l2, r2, t2, b2 = bounds(other)
            assert right <= l2 or r2 <= left or bottom <= t2 or b2 <= top, (k, other)
    for name, (_, y) in coords.items():
        row = (y - coords["lok_prekaiser_aviation"][1]) // 70
        year = int(value(block(tech, name), "start_year"))
        assert year == (100 + (row - 2) * 2 if row else 90), (name, year, row)
    rows = (90, 100, 104, 108, 112, 116)
    columns = {"light": -210, "medium": 0, "heavy": 210}
    root = "lok_prekaiser_aviation"  # One technology opens all three columns.
    for i, year in enumerate(rows):
        assert gui.count(f'text = "{"Pre-100" if year < 100 else year} AKA"') == 2, year
        if 1 <= i <= 4:
            for size, x in columns.items():
                name = f"lok_air_{size}{i}"
                assert owner[name] == root and coords[name][0] == coords[root][0] + x
                assert coords[name][1] == coords[root][1] + i * 140
    assert 'lok_air_weapons' not in tech
    for name, module in [('early_bombs', 'bomb_locks'),
                         ('heavy_bombs', 'heavy_bomb_locks'), ('aa_lmg', 'light_mg_2x'), ('aa_hmg', 'heavy_mg_2x'),
                         ('aa_cannon_1', 'aircraft_cannon_1_1x'), ('aa_cannon_2', 'large_aircraft_cannon_1x'),
                         ('aa_cannon_3', 'aircraft_cannon_2_1x'), ('aircraft_construction', 'floats'),
                         ('survivability_studies', 'armor_plate_medium'), ('range_improvements', 'drop_tanks'),
                         ('lok_prekaiser_aviation', 'recon_camera'), ('air_torpedoe_1', 'torpedo_mounting'),
                         ('air_torpedoe_2', 'torpedo_mounting_2'), ('air_torpedoe_3', 'torpedo_mounting_3')]:
        assert module in block(block(tech, name), 'enable_equipment_modules').split(), name
    missiles = ["aa_cannon_1", "aa_cannon_2", "aa_cannon_3"]
    assert len({coords[n][0] for n in missiles}) == 1, "The missile technologies are one column"
    assert [re.findall(r"leads_to_tech = (\w+)", block(tech, n)) for n in missiles] == [missiles[1:2], missiles[2:], []]
    assert [n for n in missiles if "cannon_defense_turret" in block(tech, n)] == ["aa_cannon_2"]
    assert "photo_reconnaisance = {" not in tech and "large_plane_airframe_0" not in tech, "Removed technologies or airframes are back"
    print(f"Checked {len(coords)} aviation positions and individual component research")


def check_links(modules, variants, tech):
    """Each atomic role needs a unit, a designer window and an AI design, and both trees must open the same doors."""
    atomic = ["lok_atomic_airframe", *re.findall(r"^\t(lok_atomic_\w+) = \{", variants, re.M)]
    units, plans = read("common/units/air.txt"), read("common/ai_equipment/lok_planes.txt")
    windows = read("interface/equipmentdesigner/planes/plane_blueprints_generic.gui")
    assert atomic == ["lok_atomic_airframe", "lok_atomic_fighter"], "The Atomic Airframe is a tactical bomber or a heavy fighter only"
    frame = read("common/units/equipment/plane_airframes.txt")
    frame = block(frame, "lok_atomic_airframe")
    assert block(frame, "allowed_types").split() == ["tactical_bomber", "heavy_fighter"]
    assert block(block(frame, "fixed_main_weapon_slot"), "allowed_module_categories").split() == ["tac_weapon", "fighter_weapon"]
    names = read("localisation/english/replace/lok_aviation_l_english.yml")
    slots = lambda text: set(re.findall(r"\b((?:fixed|special|engine)\w*_slot(?:_\d)?) = \{", text))
    large = slots(block(read("common/units/equipment/plane_airframes.txt"), "large_plane_airframe_4"))
    assert slots(frame) == large, ("The Atomic Airframe has every slot of the large one", slots(frame) ^ large)
    limits = lambda text: sorted(re.findall(r"module_count_limit = \{\s*\w+ = (\w+)\s*count < (\d+)", text))
    wide = block(read("common/units/equipment/plane_airframes.txt"), "large_plane_airframe").replace("_large", "_medium")
    assert limits(frame) == limits(wide), "The Atomic Airframe has the limits of the large one"
    for family in atomic:
        assert len(re.findall(rf"need = \{{ {family} = 1 \}}", units)) == 1, family
        assert f'"equipment_designer_{family}"' in windows and f" {family}_unit:" in names, family
        assert f"type = {family}_1\n" in plans, family
    for role in ("fighter", "cas", "naval_bomber", "tactical_bomber", "heavy_fighter",
                 "strategic_bomber", "scout_plane", "maritime_patrol"):
        assert f"roles = {{ air_{role} }}" in plans, role
    engines = [block(modules, f"jet_engine_axial_{n}x") for n in (1, 2, 3, 4)]
    thrust = [float(value(e, "thrust")) for e in engines]
    cost = [float(value(e, "build_cost_ic")) for e in engines]
    assert thrust == sorted(thrust) and cost == sorted(cost)
    for name in re.findall(r"^\t((?:jet_engine_|lok_tokamak)\w+) = \{", modules, re.M):
        assert float(value(block(modules, name), "fuel_consumption")) == 0, name
        assert ("supertensiles" if "tokamak" in name else "fissiles") in re.findall(r"(\w+) =", block(block(modules, name), "build_cost_resources")), name
    speed = float(re.search(r"AIR_WING_MAX_STATS_SPEED = (\d+)", read("common/defines/lok_air.lua"))[1])
    assert speed >= 4500
    fixed = "fighter|CAS|naval_bomber|heavy_fighter|tactical_bomber|strategic_bomber"
    for path in ("common/special_projects/projects/lok_projects.txt", "common/scripted_effects/CKG_navy.txt", "common/scripted_effects/CKG_air.txt",
                 "common/ai_strategy/default.txt", "common/ai_equipment/generic_tank.txt"):
        for line in read(path).splitlines():
            if re.search(rf"has_tech = (?:{fixed})[123]\b", line):
                assert "has_tech = lok_air_" in line, (path, line.strip())
    shared = set(re.findall(r"\w+", " ".join(re.findall(r"categories = \{([^}]*)\}", tech))))
    for path in (ROOT / "common/national_focus").glob("*.txt"):
        for category in re.findall(r"category = (light_fighter|cas_bomber|naval_bomber|tactical_bomber|cat_heavy_fighter|cat_strategic_bomber)\b", read(path.relative_to(ROOT))):
            assert category in shared, (path.name, category)


def main():
    equipment = "common/units/equipment/"
    planes = read(equipment + "plane_airframes.txt")
    modules = read(equipment + "modules/00_plane_modules.txt")
    variants = read(equipment + "x_plane_airframes.txt")
    tech = read("common/technologies/bba_air_techs.txt")
    projects = read("common/special_projects/projects/air_projects.txt")
    electronics = read("common/technologies/electronic_mechanical_engineering.txt")
    aviation = read("localisation/english/replace/lok_aviation_l_english.yml")
    keys = set(re.findall(r'^\t(\w+) = \{', modules, re.M)) - {"limit"}
    assert len(keys) == 98, len(keys)
    assert not {"lok_liquid_metal_jet", "lok_gas_core_jet", "lok_nuclear_salt_rocket", "armor_piercing_bomb_locks"} & keys, "Removed components are back"
    for path in (equipment + "plane_airframes.txt", equipment + "x_plane_airframes.txt", "common/units/air.txt", "common/ai_equipment/lok_planes.txt", "common/technologies/bba_air_techs.txt", "common/script_enums.txt"):
        assert "cv_small_plane" not in read(path), ("The small airframe is carrier capable itself", path)
    assert value(block(planes, "small_plane_airframe"), "carrier_capable") == "yes"
    assert "plane_rocket_engine_type" not in planes + modules, "Chemical rocket engines were removed"
    sprites = read("interface/plane_modules_icons.gfx") + read("interface/LOK_aviation.gfx")
    for k in keys:
        picture = re.search(rf'"GFX_EMI_{k}"\s*texture[Ff]ile\s*=\s*"([^"]+)"', sprites)
        assert picture and (ROOT / picture[1]).exists(), ("icon", k)
    for category in set(re.findall(r"^\t\tcategory = (lok_\w+)", modules, re.M)):
        assert f" EQ_MOD_CAT_{category}_TITLE:" in aviation, ("The module list shows no name", category)
    auxiliary = "".join(read(f"common/technologies/{name}.txt") for name in
                        ("air_techs", "artillery", "infantry", "MTG_naval_Support"))
    check_tree(tech)
    equipment_enum = set(block(read("common/script_enums.txt"), "script_enum_equipment_bonus_type").split())
    roles = re.findall(r"^\s*(lok_atomic_\w+) = \{", variants, re.M)
    for k in ["lok_atomic_airframe", *roles]:
        assert {k, k + "_1"} <= equipment_enum
    assert {"transport_plane_equipment_2", "transport_plane_equipment_3", "jet_tac_bomber_equipment_3"} <= equipment_enum
    assert "has_dlc" not in block(read("common/ai_equipment/lok_planes.txt"), "available_for")
    assert not re.search(r"jet_(heavy_fighter|tactical_bomber)2", read("common/scripted_effects/CKG_air.txt"))
    grants = re.findall(r'enable_equipment_modules\s*=\s*\{(?:[^{}]|\{[^{}]*\})*\}', tech + projects + electronics + auxiliary)
    assert not keys - set(re.findall(r'\w+', ' '.join(grants))), keys - set(re.findall(r'\w+', ' '.join(grants)))
    assert not keys - set(re.findall(r'^\s*(\w+):', aviation, re.M))
    ram = block(projects, "sp_air_jet_engine")
    atomic = block(projects, "sp_air_supersonic_jet")
    assert "tank_gas_turbine_engine" not in ram and "lok_air_engine3" in block(ram, "available")
    assert "sp:sp_air_jet_engine" in block(atomic, "available")
    assert "lok_tokamak_jet" in block(electronics, "cold_nuclear_fusion_theory")
    for size in ["light", "medium", "heavy"]:
        assert f"lok_air_{size}3" in block(atomic, "available")
        assert f"lok_air_{size}4" in block(tech, f"lok_air_{size}3")
        assert not re.search(r'\b(allow|dependencies)\s*=', block(tech, f"lok_air_{size}4"))
    for number, year in enumerate((90, 104, 112), 1):
        assert int(value(block(tech, f"lok_transport_plane{number}"), "start_year")) == year
    families = ["small_plane_airframe", "medium_plane_airframe", "large_plane_airframe"]
    speeds = [[550, 1600, 1900, 2200, 2500], [450, 1350, 1600, 1850, 2100], [None, 900, 1100, 1400, 1700]]
    engines = {k: value(block(modules, k), "category") for k in keys if "thrust" in block(modules, k)}
    for family in families + ["lok_atomic_airframe"]:
        special = family.startswith("lok_")
        for t in ([1] if special else range(family == families[-1], 5)):
            frame = block(planes, f"{family}_{t}")
            slots = block(planes, family) if "module_slots = inherit" in frame else frame
            categories = block(block(slots, "engine_type_slot"), "allowed_module_categories").split()
            for engine, category in engines.items():
                if engine.startswith("jet_engine_axial") or category == "lok_fusion_engine":
                    assert (category in categories) == special, (family, t, engine)
                elif engine.startswith("jet_engine_"):
                    assert (category in categories) == (family == families[-1] and engine.endswith(("4x", "6x"))), (family, t, engine)
                elif special:
                    assert category not in categories, engine
            if special:
                tests = {**{f"jet_engine_axial_{n}x": 3200 for n in (1, 2, 3, 4)}, "lok_tokamak_jet": 4500}
            else:
                size = families.index(family)
                n = [1, 2, 4][size]
                tests = {f"engine_{t}_{n}x" if t else f"lok_prop_{n}": speeds[size][t]}
            for engine, target in tests.items():
                assert engines[engine] in categories
                change = re.search(r'maximum_speed = ([\d.]+)', block(modules, engine))
                speed = int(value(frame, "maximum_speed")) * (1 + (float(change[1]) if change else 0))
                assert abs(speed - target) < 1, (family, t, speed)
    import air_ai_designs as AI
    assert (ROOT / AI.FILE).read_text(encoding="utf-8").replace("\r\n", "\n") == AI.generate(), "Run air_ai_designs.py"
    data, count = AI.Data(), 0
    designs = read("common/scripted_effects/LOK_starting_aircraft_variants.txt") + read(AI.FILE)
    for kind, mounted in re.findall(r'type = (\w+)\s+(?:allow_without_tech = yes\s+)?modules = \{([^}]*)\}', designs):
        mounted = dict(re.findall(r"(\w+) = (\w+)", mounted))
        assert {"fixed_main_weapon_slot", "engine_type_slot"} <= mounted.keys(), kind
        faults = data.faults(kind, mounted)
        assert not faults, faults
        count += 1
    # Every component of an AI design comes from a technology or project that the design asks for.
    giver = {}
    for source, prefix in ((tech, ""), (electronics, ""), (read("common/technologies/artillery.txt"), ""), (projects, "sp:")):
        for name in re.findall(r"^\t?(\w+) = \{", source, re.M):
            for grant in AI.blocks(AI.blocks(source, name)[0], "enable_equipment_modules"):
                for mod in re.findall(r"\w+", grant):
                    giver.setdefault(mod, set()).add(prefix + name)
    led = [(child, name) for name in re.findall(r"^\t(\w+) = \{", tech, re.M) for child in re.findall(r"leads_to_tech = (\w+)", AI.blocks(tech, name)[0])]
    parents = {child: name for child, name in led if [c for c, _ in led].count(child) == 1}
    for gate, mounted in re.findall(r"AND = \{([^}]*)\}.*?modules = \{([^}]*)\}", read(AI.FILE), re.S):
        asked = set(re.findall(r"(?:has_tech|completed) = ([\w:]+)", gate))
        for _ in range(5):  # A technology implies the one that leads to it.
            asked |= {parents[n] for n in asked if n in parents}
        for mod in set(re.findall(r"= (\w+)", mounted)) - {"empty"}:
            assert giver[mod] & asked, (mod, giver[mod], gate)
    assert count >= 50
    check_links(modules, variants, tech)
    print(f"Aviation OK: {len(keys)} modules, 15 frames, {count} AI and starting designs")


if __name__ == "__main__":
    main()

