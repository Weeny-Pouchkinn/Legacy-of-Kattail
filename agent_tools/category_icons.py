"""Icons that stand for a whole category of ship or tank designer components: a typical component, without a numeral.

    python agent_tools/category_icons.py [--install]    review sheet in agent_tools/output/category_icons

The drawings come from ship_icons.py and component_icons.py. A category with a base game picture of its own gets ours at
the same path. Where several share one picture, that path gets one common drawing (COMMON) and each sprite is also
defined again in a zz_ file, so a definition that lost to the base game's would still show our art.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import re
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation

import component_icons as C
import ship_icons as N

P, M = C.P, C.M
OUTPUT = P.ROOT / "agent_tools/output/category_icons"
SPRITES = "interface/zz_LOK_component_categories.gfx"
NAVAL = "gfx/interface/equipmentdesigner/naval/modules/icons"
TANKS = "gfx/interface/equipmentdesigner/tanks/modules"
COMMON = {"light_battery_icn": "ship_light_battery", "heavy_battery_icn": "ship_heavy_battery", "engine_icn": "cruiser_ship_engine",
          "airplane_launcher_icn": "ship_airplane_launcher", "deck_space_icn": "ship_deck_space", "armor_thick_icn": "ship_heavy_armor",
          "armor_thin_icn": "ship_cruiser_armor", "EMI_tank_radio_module": "tank_radio_module"}
SHIP = dict(x.split("=") for x in """ship_light_battery=ship_light_battery_1 dp_light_battery=dp_light_battery_1
ship_light_medium_battery=ship_light_medium_battery_1 ship_medium_battery=ship_medium_battery_1 ship_heavy_battery=ship_heavy_battery_1
ship_super_heavy_battery=ship_super_heavy_battery_1 ship_secondaries=ship_secondaries_1 ship_dp_secondaries=dp_ship_secondaries_1
ship_anti_air=ship_anti_air_1 ship_fire_control_system=ship_fire_control_system_2 ship_radar=ship_radar_1 ship_sonar=ship_sonar_1
light_ship_engine=light_ship_engine_1 sub_ship_engine=sub_ship_engine_1 cruiser_ship_engine=cruiser_ship_engine_1
heavy_ship_engine=heavy_ship_engine_1 carrier_ship_engine=carrier_ship_engine_1 lok_cruiser_core=lok_cruiser_core_1
lok_heavy_core=lok_heavy_core_1 lok_titan_core=lok_titan_core_1 ship_torpedo=ship_torpedo_1 ship_torpedo_sub=ship_torpedo_sub_1
ship_mine_layer=ship_mine_layer_1 ship_mine_layer_sub=ship_mine_layer_sub ship_mine_warfare=ship_mine_sweeper_1
ship_depth_charge=ship_depth_charge_2 ship_sub_snorkel=ship_sub_snorkel_1 ship_airplane_launcher=ship_airplane_launcher_1
ship_deck_space=ship_deck_space ship_extra_fuel_tank=ship_extra_fuel_tank ship_heavy_armor=ship_armor_bb_1
lok_super_heavy_armor=ship_armor_shbb ship_cruiser_armor=ship_armor_cruiser_2 ship_carrier_armor=ship_armor_carrier_deck""".split())
# The projectors have theirs from module_icons.py. The two reactor categories and the legs already use the mod's own component icon.
TANK = dict(x.split("=") for x in """tank_engine_type=tank_diesel_engine tank_armor_type=tank_welded_armor
tank_suspension_type=tank_torsion_bar_suspension tank_non_tracked_suspension_type=tank_wheeled_suspension
tank_light_turret_type=tank_light_two_man_tank_turret tank_medium_turret_type=tank_medium_two_man_tank_turret
tank_heavy_turret_type=tank_heavy_three_man_tank_turret tank_super_heavy_turret_type=tank_super_heavy_four_man_tank_turret
tank_modern_turret_type=tank_modern_tank_turret tank_small_main_armament=tank_auto_cannon
tank_medium_main_armament=tank_medium_cannon tank_heavy_main_armament=tank_heavy_cannon
tank_super_heavy_main_armament=tank_super_heavy_cannon tank_radio_module=tank_radio_1 tank_special_module=stabilizer
tank_secondary_turret=secondary_turret_small_cannon lc_main_armament=lc_heavy_naval_guns lc_secondary_armament=lc_medium_cannon_turret
lc_additional_armament=lc_light_anti_air_battery lc_radio_module=lc_radio_1 lc_aerial_deployment=lc_aircraft_catapult
lc_external_features=lc_armored_skirts lc_structural_features=lc_internal_ammunition_compartments""".split())


def make(category):
    ship = category in SHIP
    source, w, h, mark = None, 76 if ship else 56, 42, None
    box = (8, 3.6, 68, 38.4) if ship else (3, 3.6, 53, 38.4)
    if category.endswith("_core") or category in ("dp_light_battery", "ship_dp_secondaries"):
        file = "sub_nuclear_engine" if category.endswith("_core") else "dp_light_battery_icn"
        old = Image.open(P.GAME / NAVAL / f"{file}.dds").convert("RGBA")
        source, (w, h) = np.asarray(old), old.size
        mark = np.logical_or(*N.signs(old, "" if category.endswith("_core") else "/dp_"))
        box = (17, 3.6, 66, 38.4) if category.endswith("_core") else (5, 3.6, 53, 38.4)
    function, view = (N if ship else C).drawing((SHIP if ship else TANK)[category])
    page = np.asarray(M.draw(function(), view, box, (w, h))).copy()
    if mark is not None:
        page[binary_dilation(mark, iterations=1) & ~mark] = (9, 14, 20, 255)
        page[mark] = source[mark]
    result = Image.fromarray(page)
    result.save(OUTPUT / f"{category}.png")
    return category, None if category in ("dp_light_battery", "ship_dp_secondaries") else M.fault(result)


def sprite(category):
    return f"GFX_{'SMI' if category in SHIP else 'EMI'}_{category}"


def texture(category):
    return f"{NAVAL if category in SHIP else TANKS}/lok_category_{category.removeprefix('lok_')}.dds"


def base_game():
    """{sprite: texture} and {texture: number of sprites that use it}."""
    sprites = {}
    for path in (P.GAME / "interface").rglob("*.gfx"):
        sprites |= dict(re.findall(r'name\s*=\s*"(GFX_\w+)"\s*texture[Ff]ile\s*=\s*"([^"]+)"', path.read_text("utf-8-sig", errors="replace")))
    return sprites, Counter(t.lower() for t in sprites.values())


def install():
    ours = {c: None for c in [*SHIP, *TANK]}
    sprites, uses = base_game()
    for path in (P.ROOT / "interface").glob("*.gfx"):
        if path.name == SPRITES.split("/")[1]:
            continue
        text = new = path.read_bytes().decode("utf-8")
        for c in list(ours):
            new, n = re.subn(rf'(name\s*=\s*"{sprite(c)}"\s*texture[Ff]ile\s*=\s*")[^"]*', lambda m: m[1] + texture(c), new)
            if n:
                del ours[c]
        if new != text:
            path.write_bytes(new.encode("utf-8"))
    own_path = [c for c in ours if uses[sprites.get(sprite(c), "").lower()] == 1]
    for c in own_path:
        del ours[c]
        Image.open(OUTPUT / f"{c}.png").save(P.ROOT / sprites[sprite(c)])
    for file, c in COMMON.items():
        Image.open(OUTPUT / f"{c}.png").save(P.ROOT / sprites[sprite(c)])
        assert sprites[sprite(c)].endswith(f"/{file}.dds"), c
    for c in [*SHIP, *TANK]:
        if c not in own_path:
            Image.open(OUTPUT / f"{c}.png").save(P.ROOT / texture(c))
    lines = ["# Generated by agent_tools/category_icons.py: categories that share a base game picture or have none.", "spriteTypes = {"]
    lines += [f'\tspriteType = {{ name = "{sprite(c)}" texturefile = "{texture(c)}" }}' for c in ours] + ["}", ""]
    (P.ROOT / SPRITES).write_bytes("\r\n".join(lines).encode("utf-8"))
    print("Installed", len(SHIP) + len(TANK), "-", len(own_path), "at the base game's path,", len(ours), "defined in", SPRITES)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    names = [*SHIP, *TANK]
    with ProcessPoolExecutor(6) as pool:
        for name, why in pool.map(make, names):
            if why:
                print(name, why)
    page = Image.new("RGB", (8 * 200, -(-len(names) // 8) * 116), (62, 66, 58))
    pen = ImageDraw.Draw(page)
    for i, name in enumerate(names):
        x, y = i % 8 * 200, i // 8 * 116
        icon = Image.open(OUTPUT / f"{name}.png")
        big = icon.resize((icon.width * 2, icon.height * 2), Image.LANCZOS)
        pen.text((x + 4, y + 3), name, fill="white", font_size=11)
        page.paste(big, (x + 4, y + 20), big)
    page.save(OUTPUT / "review.png")
    print("Drew", len(names))
    if "--install" in sys.argv:
        install()


if __name__ == "__main__":
    main()
