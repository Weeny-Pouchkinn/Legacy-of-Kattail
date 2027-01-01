"""Technology tree icons of the air, ship and tank component technologies, drawn from the designer components they unlock.

    python agent_tools/tech_icons.py [NAME ...] [--install]    PNGs and a review sheet in agent_tools/output/tech_icons

Each technology shows one component of plane_icons.py, ship_icons.py or component_icons.py on the 64 pixel canvas of the tree, with the
numeral the component has. The tank armour and engine upgrades share one component each and differ by numeral only (user decision).
--install writes the textures and points the sprites GFX_<technology>_medium at them.
"""
from concurrent.futures import ProcessPoolExecutor
import re
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation

import component_icons as C
import plane_icons as A
import ship_icons as N
from component_icons import M, P

OUTPUT = P.ROOT / "agent_tools/output/tech_icons"
FOLDER = "gfx/interface/technologies"
SIZE = (64, 64)
# Technology: (kind, component, numeral).
TECHS = {
    "engines_1": ("air", "lok_prop_1", 0), **{f"lok_air_engine{n}": ("air", f"engine_{n}_1x", n) for n in (1, 2, 3, 4)},
    "early_bombs": ("air", "bomb_locks", 0), "heavy_bombs": ("air", "heavy_bomb_locks", 0),
    "air_torpedoe_1": ("air", "torpedo_mounting", 1), "air_torpedoe_2": ("air", "torpedo_mounting_2", 2), "air_torpedoe_3": ("air", "torpedo_mounting_3", 3),
    "aa_lmg": ("air", "light_mg_2x", 0), "aa_hmg": ("air", "heavy_mg_2x", 0), "aa_cannon_1": ("air", "aircraft_cannon_1_1x", 1), "aa_cannon_3": ("air", "aircraft_cannon_2_1x", 3),
    "aa_cannon_2": ("air", "large_aircraft_cannon_1x", 2), "survivability_studies": ("air", "self_sealing_fuel_tanks_small", 0), "range_improvements": ("air", "drop_tanks", 0),
    "aircraft_construction": ("air", "non_strategic_materials_large", 0), "airdrop_mines_bba": ("air", "airdropped_mines", 0), "airsweep_mines_bba": ("air", "demining_coil", 0),
    "basic_battery": ("ship", "ship_heavy_battery_1", 0), "basic_light_battery": ("ship", "ship_light_battery_2", 2), "improved_light_battery": ("ship", "ship_light_battery_3", 3),
    "advanced_light_battery": ("ship", "ship_light_battery_4", 4), "lok_strike_battery": ("ship", "ship_medium_battery_2", 2), "lok_smart_battery": ("ship", "ship_medium_battery_3", 3), "lok_satlink_battery": ("ship", "ship_medium_battery_4", 4),
    "basic_heavy_battery": ("ship", "ship_heavy_battery_2", 2), "improved_heavy_battery": ("ship", "ship_heavy_battery_3", 3),
    "advanced_heavy_battery": ("ship", "ship_heavy_battery_4", 4), "basic_dp_light_battery": ("ship", "ship_anti_air_2", 2), "improved_dp_light_battery": ("ship", "ship_anti_air_3", 3),
    "advanced_dp_light_battery": ("ship", "ship_anti_air_4", 4), **{f"fire_control_methods_{n}": ("ship", f"ship_fire_control_system_{n}", n) for n in (1, 2, 3)},
    "improved_ship_torpedo_launcher": ("ship", "ship_torpedo_2", 2), "advanced_ship_torpedo_launcher": ("ship", "ship_torpedo_3", 3), "modern_ship_torpedo_launcher": ("ship", "ship_torpedo_4", 4),
    "improved_depth_charges": ("ship", "ship_depth_charge_2", 2), "advanced_depth_charges": ("ship", "ship_depth_charge_3", 3), "modern_depth_charges": ("ship", "ship_depth_charge_4", 4),
    "basic_cruiser_armor_scheme": ("ship", "ship_armor_cruiser_2", 2), "basic_heavy_armor_scheme": ("ship", "ship_armor_bb_2", 2), "improved_heavy_armor_scheme": ("ship", "ship_armor_bb_3", 3),
    "lok_scout_helo": ("ship", "ship_airplane_launcher_1", 0), "improved_airplane_launcher": ("ship", "ship_airplane_launcher_2", 0),
    "basic_submarine_snorkel": ("ship", "ship_sub_snorkel_1", 1), "improved_submarine_snorkel": ("ship", "ship_sub_snorkel_2", 2),
    **{f"lok_titan_propulsion_{n}": ("ship", f"carrier_ship_engine_{n}", n) for n in (2, 3, 4)}, "lok_advanced_naval_reactors": ("ship", "lok_titan_core_2", "atom"),
    "basic_naval_mines": ("ship", "ship_mine_layer_1", 0), "submarine_mine_laying": ("ship", "ship_mine_layer_sub", 0),
    **{f"armor_tech_{n}": ("tank", "tank_riveted_armor", n) for n in (1, 2, 3, 4)}, **{f"engine_tech_{n}": ("tank", "tank_diesel_engine", n) for n in (1, 2, 3, 4)},
}
# Technologies that show the picture of another one.
SAME = {**{f"lok_fixed_{kind}_{n}": f"{kind}_tech_{n}" for kind in ("armor", "engine") for n in (1, 2, 3, 4)}, "airdrop_mines": "airdrop_mines_bba", "airsweep_mines": "airsweep_mines_bba"}


def sign(mark):
    """The numeral, or the atom sign on its dark disc, in the place it has in the base game's tech icons."""
    atom = mark == "atom"
    image = np.asarray(Image.open(P.GAME / FOLDER / f"nsb_engine_tech_{mark}.dds" if not atom else P.ROOT / FOLDER / "naval_nuclear_power.dds").convert("RGBA"))
    a = image.astype(int)
    gold = (a[..., 0] > a[..., 2] + 70) & (a[..., 3] > 120)
    if atom:
        y, x = np.nonzero(gold)
        gy, gx = np.mgrid[:image.shape[0], :image.shape[1]]
        gold = (gy - (y.min() + y.max()) / 2) ** 2 + (gx - (x.min() + x.max()) / 2) ** 2 <= (max(np.ptp(y), np.ptp(x)) / 2 + 2) ** 2
        gold &= image[..., 3] > 0
    return image, gold


def make(name):
    kind, component, mark = TECHS[name]
    function, view = {"air": lambda: A.ICONS[component][:2], "ship": lambda: N.drawing(component), "tank": lambda: C.drawing(component)}[kind]()
    page = np.asarray(M.draw(function(), view, (4, 7, 60, 53 if mark else 57), SIZE, A.paint_of(component) if kind == "air" else None)).copy()
    if mark:
        source, spot = sign(mark)
        page[binary_dilation(spot, iterations=1) & ~spot] = (9, 14, 20, 255)
        page[spot] = source[spot]
    Image.fromarray(page).save(OUTPUT / f"{name}.png")
    return name


def sheet(names):
    wide = 11
    page = Image.new("RGB", (wide * 150, -(-len(names) // wide) * 150), (62, 66, 58))
    pen = ImageDraw.Draw(page)
    for i, name in enumerate(names):
        x, y = i % wide * 150, i // wide * 150
        image = Image.open(OUTPUT / f"{name}.png")
        big = image.resize((128, 128), Image.LANCZOS)
        page.paste(big, (x + 10, y + 18), big)
        pen.text((x + 4, y + 3), name[:26], fill="white", font_size=10)
    page.save(OUTPUT / "review.png")


def install(names):
    for name in names:
        Image.open(OUTPUT / f"{name}.png").save(P.ROOT / FOLDER / f"lok_tech_{name}.dds")
    done = set()

    def point(match):
        tech = SAME.get(match[2], match[2])
        if tech not in names:
            return match[0]
        done.add(match[2])
        return f"{match[1]}{FOLDER}/lok_tech_{tech}.dds{match[3]}"

    for file in sorted((P.ROOT / "interface").rglob("*.gfx")):
        raw = file.read_bytes()
        new = re.sub(r'(name\s*=\s*"GFX_(\w+)_medium"\s*texture[Ff]ile\s*=\s*")[^"]+(")', point, raw.decode("utf-8", "surrogateescape")).encode("utf-8", "surrogateescape")
        if new != raw:
            file.write_bytes(new)
            print("Changed", file.relative_to(P.ROOT))
    assert set(names) <= done, ("no sprite", set(names) - done)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    names = [a for a in sys.argv[1:] if a != "--install"] or list(TECHS)
    with ProcessPoolExecutor(6) as pool:
        list(pool.map(make, names))
    if "--install" in sys.argv:
        install(names)
    sheet(names)
    print("Drew", len(names))


if __name__ == "__main__":
    main()
