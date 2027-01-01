"""Static checks for Legacy of Kattail's naval designer and initial orders of battle."""
from collections import Counter
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
EQ = ROOT / "common/units/equipment"
ENGINE = "fixed_ship_engine_slot"
FIXED = {"ballistic_submarine_1": 2000, "ballistic_submarine_2": 3000, "hyper_carrier_1": 100000}
# (legal drive categories, IC for each conventional reference fit)
CLASSES = {
    "destroyer": ("light_ship_engine", [900, 1100, 1300, 1500]),
    "light_cruiser": ("cruiser_ship_engine", [1800, 1650, 1700, 2000]),
    "heavy_cruiser": ("cruiser_ship_engine lok_cruiser_core", [4800, 5500, 6400, 7400]),
    "battleship": ("heavy_ship_engine lok_heavy_core", [12000, 12000, 13000, 14000]),
    "carrier": ("heavy_ship_engine lok_heavy_core", [7000, 8000, 10000, 11000]),
    "SH_battleship": ("carrier_ship_engine lok_titan_core", [20000, 25000]),
    "super_carrier": ("carrier_ship_engine lok_titan_core", [14000, 20000]),
    "submarine": ("sub_ship_engine", [360, 450, 580, 660]),
}


def read(path):
    return re.sub(r"#.*", "", (ROOT / path).read_text(encoding="utf-8-sig"))


def blocks(text, key):
    """Yield the contents of matching blocks, skipping quoted braces."""
    for match in re.finditer(r"\b" + key + r"\s*=\s*\{", text):
        depth = 1
        for token in re.finditer(r'"[^"\n]*"|[{}]', text[match.end():]):
            depth += (token[0] == "{") - (token[0] == "}")
            if not depth:
                yield text[match.end():match.end() + token.start()]
                break
        else:
            raise ValueError(f"Unclosed {key}")


def entries(path):
    return dict(re.findall(r"^\t(\w+)\s*=\s*\{(.*?)^\t\}", read(path), re.M | re.S))


def values(text):
    return {k: v.strip('"') for k, v in re.findall(r'(\w+)\s*=\s*("[^"]*"|[\w.-]+)', text)}


def words(text, key):
    return {v for group in blocks(text, key) for v in group.split()}


def stat(text, key):
    return float(values(text).get(key, 0))


def validate_support_tree(support, gui):
    folder = "mtgnavalsupportfolder"
    panel = next(b for b in blocks(gui, "containerWindowType") if b.lstrip().startswith(f'name = "{folder}"'))
    assert 'text = "Pre-100 AKA"' not in panel
    assert re.findall(r'text = "(\d+) AKA"', panel) == ["100", "104", "108", "112"]
    assert re.findall(r'name = "(\w+_tree)"', panel) == ["basic_battery_tree"]
    nodes = {k: b for k, b in support.items() if folder in b}
    reactor = entries(
        "common/technologies/electronic_mechanical_engineering.txt"
    )["naval_nuclear_power"]
    assert values(reactor)["force_use_small_tech_layout"] == "yes"
    assert values(next(blocks(nodes["lok_advanced_naval_reactors"], "dependencies")))["naval_nuclear_power"] == "1"
    if folder in reactor:
        nodes["naval_nuclear_power"] = reactor
    prereqs = values(next(blocks(reactor, "dependencies")))
    assert prereqs == {"basic_battery": "1", "nuclear_power_plant_tech": "1"}
    for key, body in nodes.items():
        categories = next(blocks(body, "categories"), "").split()
        assert len(categories) == len(set(categories)), key
    positions = {}
    for key, body in nodes.items():
        tab = next(b for b in blocks(body, "folder") if folder in b)
        pos = values(next(blocks(tab, "position")))
        slot = (int(pos["x"]), int(pos["y"]))
        if slot in positions:
            assert key == positions[slot] + "_bba", (key, slot)
        positions[slot] = key
        if key.startswith("lok_titan_propulsion_") or key in (
            "naval_nuclear_power", "lok_advanced_naval_reactors",
        ):
            assert values(body)["force_use_small_tech_layout"] == "yes", key
    # Surface batteries, satlink cells and capital batteries are separate rows under their own labels.
    for row, label, chain in (
        (0, "basic_battery", ("basic_light_battery", "improved_light_battery", "advanced_light_battery")),
        (2, "lok_strike_battery", ("lok_strike_battery", "lok_smart_battery", "lok_satlink_battery")),
        (4, "basic_heavy_battery", ("basic_heavy_battery", "improved_heavy_battery", "advanced_heavy_battery")),
    ):
        assert [positions.get((row, y)) for y in (2, 8, 14)] == list(chain), label
        assert f'name = "label_{label}"' in panel, label
        for tier, key in enumerate(chain, 2):
            parts = words(nodes[key], "enable_equipment_modules")
            assert (f"ship_medium_battery_{tier}" in parts) == (row == 2), key
            assert (f"ship_heavy_battery_{tier}" in parts) == (row == 4), key
    for label, y in re.findall(r'name = "label_(\w+)"\s+position = \{ x = \d+ y = (\d+)', panel):
        assert (int(y) - 64) % 140 == 0 and any(x == (int(y) - 64) // 70 for x, _ in positions), label
    reached = set()
    pending = ["basic_battery"]
    while pending:
        key = pending.pop()
        assert key not in reached, key
        reached.add(key)
        paths = re.findall(r"leads_to_tech\s*=\s*(\w+)", nodes[key])
        pending.extend(k for k in paths if k in nodes)
    assert reached == nodes.keys(), nodes.keys() - reached
    print(f"{len(nodes)} Naval Support entries connected to Naval Systems")


def validate_logistics():
    """Check native project dependencies, fixed auxiliaries and province-level starting sites."""
    supply = "naval_supply_hub"
    hq = "naval_headquarters"
    expansion = "No Compromise, No Surrender"
    buildings = entries("common/buildings/00_buildings.txt")
    for kind, cost, frame, flag in [(supply, 8000, 36, supply), (hq, 10000, 37, "naval_headquarter")]:
        b = buildings[kind]
        assert values(b)[flag] == "yes" and stat(b, "base_cost") == cost
        assert stat(b, "icon_frame") == frame and stat(b, "province_max") == 1
        assert values(b)["building"] == "naval_base" and stat(b, "level") == 8
        assert (expansion in b) == (kind == hq)
    assert "naval_leader_module" in buildings[hq]
    assert stat(buildings[hq], "per_controlled_building_extra_cost") == 5000
    assert "noOfFrames = 38" in read("interface/countrystateview.gfx")
    atlas = (ROOT / "gfx/interface/buildings/building_icon_strip.dds").read_bytes()
    assert atlas[:4] == b"DDS " and int.from_bytes(atlas[16:20], "little") == 38 * 46
    assert len(atlas) == 128 + 38 * 46 * 46 * 4
    ports = {}
    sites = {}
    for path in (ROOT / "history/states").glob("*.txt"):
        state = read(path)
        if "naval_base" not in state:
            continue
        owner = values(state).get("owner")
        for group in blocks(state, "buildings"):
            for province in re.findall(r"\b(\d+)\s*=\s*\{", group):
                b = next(blocks(group, province))
                if stat(b, "naval_base") > 0:
                    ports[province] = owner
                for kind in (supply, hq):
                    if kind in b:
                        assert kind not in sites and (kind != hq or expansion in b)
                        sites[kind] = (owner, province, stat(b, "naval_base"))
    assert sites == {hq: ("NAV", "12651", 5), supply: ("FOD", "10165", 10)}, sites

    transport = entries("common/technologies/naval.txt")
    support = entries("common/technologies/MTG_naval_Support.txt")
    gui = read("interface/countrytechtreeview.gui")
    for k, plans, divisions in [("transport", 1, 2), ("landing_craft", 3, 4), ("tank_landing_craft", 4, 5)]:
        b = transport[k]
        assert stat(b, "naval_invasion_plan_cap") == plans
        assert stat(b, "naval_invasion_division_cap") == divisions
        assert stat(b, "naval_invasion_prep_days") == -10
        assert "invasion_preparation" not in b and "naval_invasion_capacity" not in b
    assert "floating_harbor_equipment_1" in transport["landing_craft"]
    for i in (1, 2, 3):
        b = support[f"damage_control_{i}"]
        assert stat(b, "critical_receive_chance") == -0.05 and "has_dlc" not in b
        assert stat(b, "naval_critical_effect_factor") == (0 if i == 1 else -0.05)

    projects = read("common/special_projects/projects/lok_naval_logistics.txt")
    auxiliary = "sp_naval_support_ships"
    replenish = "sp_naval_underway_replenishment"
    for project, prerequisite, dlc in [(auxiliary, "transport", expansion), (replenish, "landing_craft", "Gotterdammerung")]:
        body = next(blocks(projects, project))
        assert values(body)["has_tech"] == prerequisite and dlc in body
        assert project in transport[prerequisite] and dlc in transport[prerequisite]
    assert "can_use_underway_replenishment = yes" in next(blocks(projects, replenish))
    for k in ("sp_multi_product_supply_ships", "sp_standard_tenshioned_replenishment_alongside_method"):
        assert replenish in support[k] and "Gotterdammerung" in support[k]
        assert stat(support[k], "underway_replenishment_convoy_cost") == -0.1
    validate_support_tree(support, gui)
    strategy = read("common/ai_strategy/lok_naval_logistics.txt")
    tender_plan = next(blocks(strategy, "lok_naval_support_production"))
    assert {(values(b)["type"], values(b)["id"]) for b in blocks(tender_plan, "ai_strategy")} == {
        ("equipment_production_min_factories_archetype", hull)
        for hull in ("support_ship_hull", "repair_ship_hull")
    }
    for project, milestone, children in [
        (auxiliary, "lok_fleet_auxiliaries", {"sp_improved_support_ship", "sp_improved_repair_ship"}),
        (replenish, "lok_fleet_replenishment", {"sp_multi_product_supply_ships"}),
    ]:
        reward = next(blocks(next(blocks(projects, project)), "project_output"))
        assert values(next(blocks(reward, "set_technology")))[milestone] == "1"
        marker = support[milestone]
        assert "always = no" in next(blocks(marker, "custom_trigger_tooltip"))
        assert values(marker)["has_dlc"] == values(next(blocks(projects, project)))["has_dlc"]
        assert {values(p)["leads_to_tech"] for p in blocks(marker, "path")} == children
    force = next(blocks(read("common/ai_navy/taskforce/generic_taskforce_templates.txt"), "StrikeForce_1"))
    for kind in ("support", "repair"):
        unit = kind + "_ship"
        equipment = entries(EQ / (unit + "s.txt"))
        parent = equipment[unit + "_hull"]
        assert expansion in parent and stat(parent, "fuel_consumption") > 0
        assert unit + "_1" in words(support["lok_fleet_auxiliaries"], "enable_equipments")
        tech = support["sp_improved_" + unit]
        assert auxiliary in tech and expansion in tech and unit + "_2" in words(tech, "enable_equipments")
        for tier, cost, value in [(1, 500, 100), (2, 650, 150)]:
            b = equipment[unit + "_" + str(tier)]
            assert values(b)["module_slots"] == "none" and "fissiles" not in b + parent
            assert stat(parent + b, "build_cost_ic") == cost and stat(b, "value") == value
            assert stat(b, "naval_dominance_factor") == 0
        assert unit not in next(blocks(force, "min_composition"))
        assert unit in next(blocks(force, "optimal_composition"))
    for group, key in [("carrier", "broad_naval_support"), ("screen", "screen_support_focus")]:
        doc = read(f"common/doctrines/subdoctrines/sea/navy_{group}_doctrines.txt")
        assert auxiliary in next(blocks(doc, key))
    assert "escort_carrier_support" not in read("common/ideas/navy_spirits.txt")
    assert "set_naval_oob" not in read("history/countries/IZW - Izwae.txt")
    assert not (ROOT / "history/units/IZW_1936_naval.txt").exists()
    gal = read("history/units/GAL_1936_naval.txt")
    assert values(gal)["naval_base"] == values(gal)["location"] == "1374"
    print("Port buildings, project gates, auxiliaries, damage control and invasion planning OK")
    return ports


def validate_ai_navy():
    """Every ship type in the loaded AI navy templates must exist: an unknown one crashes the game.
    replace_path does not reach subfolders, so base game files load unless a file here has their name."""
    game = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV")
    if not game.exists():
        return
    replaced = set(re.findall(r'replace_path="([^"]+)"', read(ROOT / "descriptor.mod")))

    def loaded(folder):
        files = {} if folder in replaced else {p.name: p for p in (game / folder).glob("*.txt")}
        files.update({p.name: p for p in (ROOT / folder).glob("*.txt")})
        return [(name, re.sub(r"#[^\n]*", "", p.read_text(encoding="utf-8-sig", errors="replace"))) for name, p in sorted(files.items())]

    def children(text):
        depth, name = 0, None
        for token in re.finditer(r'"[^"\n]*"|(\w+)\s*=\s*\{|[{}]', text):
            if token[0][-1] == "{":
                if not depth:
                    name, start = token[1], token.end()
                depth += 1
            elif token[0] == "}":
                depth -= 1
                if not depth and name:
                    yield name, text[start:token.start()]

    units = {u for _, t in loaded("common/units") for b in blocks(t, "sub_units") for u, _ in children(b)}
    assert "destroyer" in units
    templates = set()
    for name, t in loaded("common/ai_navy/taskforce"):
        for template, body in children(t):
            templates.add(template)
            for key in ("min_composition", "optimal_composition"):
                for composition in blocks(body, key):
                    unknown = {u for u, _ in children(composition)} - units
                    assert not unknown, f"{name}: {template} uses unknown ship types {sorted(unknown)}"
    for name, t in loaded("common/ai_navy/fleet"):
        for key in ("required_taskforces", "optional_taskforces"):
            for group in blocks(t, key):
                unknown = set(re.findall(r"(\w+)\s*=", group)) - templates
                assert not unknown, f"{name}: unknown task forces {sorted(unknown)}"


def main():
    validate_ai_navy()
    ports = validate_logistics()
    modules = entries(EQ / "modules/00_ship_modules.txt")
    category = {k: values(b)["category"] for k, b in modules.items()}
    hulls = {k: b for p in EQ.glob("ship_hull_*.txt") for k, b in entries(p).items()}
    modular = {k for k, b in hulls.items() if "archetype" in values(b)} - FIXED.keys()
    assert len(modular) == 28 and len(modules) == 101
    techs = {}
    for file in ("naval", "MTG_naval_Support", "electronic_mechanical_engineering", "LOK_misc_techs"):
        techs.update(entries(f"common/technologies/{file}.txt"))
    unlocks = {k: words(b, "enable_equipment_modules") for k, b in techs.items()}
    unlocked = set().union(*unlocks.values())
    assert modules.keys() <= unlocked, modules.keys() - unlocked
    loc = read("localisation/english/replace/lok_naval_designer_l_english.yml")
    keys = set(re.findall(r"^\s+(\w+):", loc, re.M))
    for k in modules:
        assert {k, k + "_desc", k + "_short", "modifier_module_" + k + "_design_cost_factor"} <= keys, k
        assert "EQ_MOD_CAT_" + category[k] + "_TITLE" in keys, k
    for k, price in FIXED.items():
        b = hulls[k]
        parent = values(b)["archetype"]
        assert values(b)["module_slots"] == "none" and "default_modules" not in b
        assert "upgrades" not in b + hulls[parent] and "can_convert_from" not in b
        assert stat(b, "build_cost_ic") == price and stat(b, "naval_range") == 20000
        assert stat(hulls[parent] + b, "fuel_consumption") == 0 and stat(b, "fissiles") > 0
        if k.startswith("ballistic"):
            assert parent == "ship_hull_ballistic_submarine"
    allowed, required, defaults = {}, {}, {}
    drives = set().union(*(set(d.split()) for d, _ in CLASSES.values()))
    for k in modular:
        b = hulls[k]
        parent = values(b)["archetype"]
        src = hulls[parent] if values(b).get("module_slots") == "inherit" else b
        slots = next(blocks(src, "module_slots"))
        allowed[k], required[k] = {}, set()
        for slot in re.findall(r"(\w+_slot(?:_\d+)?)\s*=\s*\{", slots):
            sb = next(blocks(slots, slot))
            allowed[k][slot] = words(sb, "allowed_module_categories")
            if values(sb)["required"] == "yes":
                required[k].add(slot)
            if slot != ENGINE:
                assert not drives & allowed[k][slot], (k, slot)
        armor = "fixed_ship_armor_slot"
        if k.startswith("SH_battleship"):
            assert armor in required[k] and allowed[k][armor] == {"lok_super_heavy_armor"}
            assert {m for m, cat in category.items() if cat in allowed[k][armor]} == {"ship_armor_shbb"}
            assert "module = ship_armor_shbb" not in src
        else:
            assert all("lok_super_heavy_armor" not in cats for cats in allowed[k].values())
        family = k.rsplit("_", 1)[0]
        assert ENGINE in required[k] and allowed[k][ENGINE] == set(CLASSES[family][0].split()), k
        assert "fissiles" not in b and "upgrades" not in b + hulls[parent], k
        defaults[k] = values(next(blocks(b, "default_modules")))
    usable = set().union(*(cats for s in allowed.values() for cats in s.values()))
    assert usable == set(category.values()), usable ^ set(category.values())

    def check_fit(k, fit, ai=False):
        assert required[k] <= fit.keys() <= allowed[k].keys(), (k, fit)
        for slot, m in fit.items():
            if m == "empty":
                assert slot not in required[k]
                continue
            assert (m if ai else category[m]) in allowed[k][slot], (k, slot, m)
            if not ai:
                forbidden = words(modules[m], "forbid_module_categories")
                assert not forbidden.intersection(category[x] for x in fit.values()), (k, m)
        if not ai:
            assert ("ship_armor_shbb" in fit.values()) == k.startswith("SH_battleship"), k
            assert list(fit.values()).count("ship_armor_carrier_deck") <= 1

    def total(k, fit, key):
        add, mul = stat(hulls[k], key), 1
        for m in fit.values():
            add += sum(stat(b, key) for b in blocks(modules[m], "add_stats"))
            mul += sum(stat(b, key) for b in blocks(modules[m], "multiply_stats"))
        return add * mul

    for k, fit in defaults.items():
        check_fit(k, fit)
        # Compare same-era components, while starter defaults remain available on a newly unlocked hull.
        family, tier = k.rsplit("_", 1)
        tier = int(tier)
        ref = {}
        for slot, m in fit.items():
            if slot == ENGINE:
                if family in ("SH_battleship", "super_carrier") and tier == 2:
                    m = "carrier_ship_engine_3"
            elif m == "ship_armor_bb_1":
                m = f"ship_armor_bb_{max(1, tier - 1)}"
            elif m.endswith("_1") and m not in ("ship_secondaries_1", "ship_super_heavy_battery_1"):
                if not (family == "submarine" and tier == 2):
                    m = m[:-1] + str(tier)
            ref[slot] = m
        check_fit(k, ref)
        price = total(k, ref, "build_cost_ic")
        assert abs(price - CLASSES[family][1][tier - 1]) < 1, (k, price)
        if k == "battleship_4":
            assert total(k, ref, "armor_value") == 80
        for core in allowed[k][ENGINE] - {category[ref[ENGINE]]}:
            for tier_id in ("1", "2"):
                m = core + "_" + tier_id
                powered = {**ref, ENGINE: m}
                assert total(k, powered, "fuel_consumption") == 0
                assert total(k, powered, "build_cost_ic") > price
                assert category[ref[ENGINE]] in modules[m] and core in modules[ref[ENGINE]]
    assert "LOK_TECH_UNLOCKED_BY_SUPERSCALED_CARRIER_TT" in techs["heavy_carrier2"]
    for tech in ("heavy_battleship", "heavy_submarine", "heavy_carrier"):
        assert "always = no" in techs[tech], tech
        assert values(next(blocks(techs[tech + "2"], "dependencies")))[tech] == "1"
    print("28 conventional benchmarks, 3 fixed ships, 101 selectable modules and 32 reactor fits OK")

    for path in (ROOT / "interface/equipmentdesigner/ships").glob("*.gui"):
        for window in blocks(read(path), "containerWindowType"):
            slot = re.match(r'\s*name\s*=\s*"(\w+_slot)"', window)
            if slot:
                children = re.findall(r'containerWindowType\s*=\s*\{\s*name\s*=\s*"([^"]+)"', window)
                assert len(set(children)) == len(children), (path, slot[1])

    ai = list(blocks(read("common/ai_equipment/generic_naval.txt"), "target_variant"))
    for v in ai:
        check_fit(values(v)["type"], values(next(blocks(v, "modules"))), ai=True)
    assert {values(v)["type"] for v in ai} == modular
    rewards = set()
    for tag in ("AUR", "KUS", "TAK"):
        focus = read(f"common/national_focus/{tag}.txt")
        for v in blocks(focus, "create_equipment_variant"):
            k = values(v).get("type")
            if k in modular:
                check_fit(k, values(next(blocks(v, "modules"))))
                rewards.add(values(v)["name"])
        for order in blocks(focus, "add_equipment_production"):
            if values(order).get("type") in modular:
                assert values(order)["version_name"] in rewards, order
    assert {"Charles", "Pythagoras", "Gilges-Class", "Stammeow-Class", "Koko-Class", "Seesteiner-Class"} <= rewards
    print(f"{len(ai)} AI targets and {len(rewards)} named modular focus rewards OK")

    effect = read("common/scripted_effects/LOK_starting_ship_variants.txt")
    common = list(blocks(effect, "if"))
    retired = re.compile(r"\b(battle_cruiser(?:_hull|_[12])?|bc_tech|early_battlecruiser|basic_battlecruiser|naval_capital_bc|PatrolDominanceForce_BC_1|escort_carrier_support|sp_naval_escort_carrier|sp_naval_submarine_carrier)\b")
    for folder in ("common", "history/countries", "history/units", "events"):
        for path in (ROOT / folder).rglob("*.txt"):
            if path.name == "LOK_rename_state_effects.txt":
                continue
            assert not retired.search(read(path)), path
    counts = Counter()
    for path in (ROOT / "history/countries").glob("*.txt"):
        country = read(path)
        if "LOK_create_starting_ship_variants" not in country:
            continue
        tag = path.name[:3]
        grants = set(re.findall(r"\b(\w+)\s*=\s*1\b", country.split("LOK_create_starting_ship_variants")[0]))
        parts = set().union(*(unlocks[t] for t in grants & techs.keys()))
        designs = {}
        variants = list(blocks(country, "create_equipment_variant"))
        for branch in common:
            limit = next(blocks(branch, "limit"))
            if not set(re.findall(r"has_tech\s*=\s*(\w+)", limit)) <= grants:
                continue
            tags = re.findall(r"tag\s*=\s*(\w+)", limit)
            if tags and ((tag in tags) != ("OR" in limit)):
                continue
            variants.extend(blocks(branch, "create_equipment_variant"))
        for v in variants:
            k = values(v).get("type")
            if k not in modular:
                continue
            fit = values(next(blocks(v, "modules")))
            check_fit(k, fit)
            assert set(fit.values()) <= parts, (tag, k, set(fit.values()) - parts)
            key = k, values(v)["name"]
            assert key not in designs, (tag, key)
            designs[key] = fit
        counts["countries"] += 1
        oob = values(country).get("set_naval_oob")
        if not oob:
            continue
        assert country.index("LOK_create_starting_ship_variants") < country.index("set_naval_oob")
        oob_text = read(f"history/units/{oob}.txt")
        counts["fleets_loaded"] += 1
        for fleet in blocks(oob_text, "fleet"):
            base = values(fleet)["naval_base"]
            assert ports.get(base) == tag, (tag, base, ports.get(base))
        for ship in blocks(oob_text, "ship"):
            eq = next(blocks(ship, "equipment"))
            k = eq.split("=")[0].strip()
            if k in FIXED:
                counts["fixed"] += 1
                continue
            assert values(eq)["owner"] == tag
            fit = designs[k, values(eq)["version_name"]]
            if "_core_" in fit[ENGINE]:
                counts["nuclear"] += 1
                if k == "heavy_cruiser_1":
                    counts["converted"] += 1
                    assert total(k, fit, "hg_attack") == 18
            else:
                counts["conventional"] += 1
    print(dict(counts))
    assert counts == Counter(countries=142, fleets_loaded=40, fixed=18, conventional=1462, nuclear=57, converted=47)


if __name__ == "__main__":
    main()
