"""Every Wonder of the level system in one table, and the game files made from it.

    python agent_tools/wonder_data.py            check that the generated files match the table
    python agent_tools/wonder_data.py --write    write them again

Change a bonus, a start level, a shore or a crossing's cost in WONDERS or CROSSINGS below, then run --write.
New Wonder: also draw an icon (wonder_icons.py or crossing_icons.py) and run wonder_assets.py.
A bonus is (what, step): what is a number of lok_wonder_modifier or a name from CUSTOM, step is the change per level.
At most three each (user decision).
"""
import re
import sys
import unicodedata
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# name: text, format (sign and percent), idea block, key in it, field (equipment only)
CUSTOM = {
    "siegebreaker_cost": ("$lok_wonder_siegebreaker_cost$", "%-", "equipment_bonus", "heavy_tank_chassis", "build_cost_ic"),
    "frigate_cost": ("$lok_wonder_frigate_cost$", "%-", "equipment_bonus", "ship_hull_light", "build_cost_ic"),
    "destroyer_cost": ("$lok_wonder_destroyer_cost$", "%-", "equipment_bonus", "ship_hull_light_cruiser", "build_cost_ic"),
    "computing_research": ("$computing_tech_research$", "%+", "research_bonus", "computing_tech", None),
}
LINE_WIDTH = 236  # Pixels for a bonus in the panel (check_widths). Names are the game's own (LOK_wonders_l_english.yml) or CUSTOM.
# The province that shows the icon of the Wonder in the province view: id: province. A building without a map model (user decision).
LANDMARKS = {
    1: 12247, 2: 102, 3: 4970, 4: 2637, 5: 15339, 6: 7459, 7: 8434, 8: 3097, 9: 10269, 10: 506, 11: 620, 12: 8058,
    13: 14436, 14: 331, 15: 8983, 16: 16307, 17: 8959, 18: 10793, 19: 10165, 20: 5071, 21: 9018, 22: 11155, 23: 16908,
    45: 15572,
    # Crossings: the province that ships pass, fourth column of map/adjacencies.csv
    26: 13071, 27: 12259, 28: 11035, 29: 20057, 30: 20035, 31: 20032, 32: 5122, 33: 20045, 34: 20036, 35: 20033, 36: 20030, 37: 20029,
    38: 6380, 39: 5199, 40: 1942, 41: 10571, 42: 8726, 43: 12489, 44: 9117,
}
# Steelloft can move (MCF_decisions.txt): state, province.
STEELLOFT = {265: 7320, 269: 1836, 294: 2018, 313: 1483, 725: 3402, 726: 10793, 727: 243, 728: 2371, 729: 3234}
# id: name, state, level at game start (None: a focus builds it), bonuses
WONDERS = {
    1: ("Grand Katown Pyramid", 509, 3, [(1, ".05"), (2, ".03"), (3, ".03")]),
    2: ("Lionsburg Riesigerwerks", 173, 3, [("siegebreaker_cost", "-.10"), (5, ".03")]),
    3: ("Great Shipyards of Auralia", 1408, 3, [(7, ".05"), ("frigate_cost", "-.05"), ("destroyer_cost", "-.05")]),
    4: ("Himezulte Megairbase", 220, 3, [(8, ".03"), (9, ".03")]),
    5: ("Purrlin Stock Exchange", 192, 3, [(10, ".03"), (11, "-.03")]),
    6: ("Südkatzelandisch Universität", 593, 3, [("computing_research", ".05"), (13, ".03")]),
    7: ("Von Kattensbach Estates", 13, 3, [(14, ".02"), (29, ".005")]),
    8: ("Frankfurr Institute", 1460, 3, [(12, ".03"), (15, ".03"), (16, ".03")]),
    9: ("Tailsbaden Borehole", 84, 3, [(17, ".03"), (11, ".01"), (18, "-80")]),
    10: ("Stronien Logistical Hub", 486, 3, [(19, ".03"), (20, ".03"), (21, ".03")]),
    11: ("Punchiestadt Orchards", 583, 3, [(22, "35"), (23, ".03"), (11, "-.02")]),
    12: ("Kiffrance Plants", 644, 3, [(24, ".03"), (25, "2"), (27, "-.15")]),
    13: ("Grüyettburg Pharmaceutics", 131, 3, [(27, ".07"), (28, ".03"), (14, ".02")]),
    14: ("Unterflusionian Monument", 602, 3, [(30, ".02"), (31, "-.03"), (0, "-.03")]),
    15: ("Great City of Charles", 349, 1, [(23, ".05"), (25, "1"), (32, "1")]),
    16: ("Rakvir Supercomputer", 218, None, [(12, ".03")]),
    17: ("Lutécie Tower", 320, 3, [(12, ".02"), (33, ".02"), (23, ".02")]),
    18: ("Steelloft", 726, 2, [(25, "1"), (32, "1")]),
    19: ("Katlantropa Dam", 1324, 3, [(38, "80"), (39, ".03"), (40, ".03")]),
    20: ("Great Lake Dam", 1018, 3, [(38, "25"), (39, ".02"), (40, ".02")]),
    21: ("Harelyne Spire", 418, 2, [(41, "2"), (25, "1"), (32, "1")]),
    22: ("Bunville Palace", 406, 3, [(14, ".02"), (23, ".03"), (42, ".02")]),
    23: ("Rewolutionawy Missile Array", 275, 3, [(43, ".03")]),
    45: ("Betharian Power Plant", 595, 2, [(38, "50"), (39, ".05")]),
}
# id: name, name in crossing_icons.py, state, and for those that are not open at the start: the states needed, thousands
# of IC, fewest weeks, political power at the end, decision flag, finish script, news event.
CROSSINGS = {
    26: ("Solkatzia Bridge (North)", "Solkatzia Bridge (N)", 1401),
    27: ("Solkatzia Bridge (Southwest)", "Solkatzia Bridge (SW)", 1402),
    28: ("Solkatzia Bridge (Southeast)", "Solkatzia Bridge (SE)", 1403),
    29: ("Norweskian Viaduct", "Norweskian Viaduct", 1903),
    30: ("Arlenisk Bridge", "Arlenisk Bridge", 1907),
    31: ("Western Kastran Viaduct", "Western Kastran Viaduct", 1909),
    32: ("Solakean Strait Bridge", "Solakean Strait Bridge", 1404, (343, 334), 146, 52, 150, "solakean_strait_bridge_being_built", "LOK_finish_solakean_strait_bridge = yes", 37),
    33: ("Laurnaise Viaduct", "Laurnaise Viaduct", 1904, (53, 72, 1905), 438, 104, 250, "lok_laurnaise_viaduct_being_built", "LOK_finish_laurnaise_viaduct = yes", 32),
    34: ("Great Flusioshian Bridge", "Great Flusioshian Bridge", 1906, (494, 906), 270, 78, 200, "lok_great_flusioshian_bridge_being_built", "LOK_finish_great_flusioshian_bridge = yes", 33),
    35: ("Kotijgrad Bridge", "Kotijgrad Bridge", 1908, (1121, 1115), 146, 52, 150, "lok_kotijgrad_bridge_being_built", "LOK_finish_kotijgrad_bridge = yes", 34),
    36: ("Eastern Kastran Tunnel", "Eastern Kastran Tunnel", 1910, (894, 890), 216, 78, 175, "lok_eastern_kastran_tunnel_being_built", "LOK_finish_eastern_kastran_tunnel = yes", 35),
    37: ("Paluushian Megatunnel", "Paluushian Megatunnel", 1911, (344, 1130), 876, 104, 350, "lok_paluushian_megatunnel_being_built", "LOK_finish_paluushian_megatunnel = yes", 36),
    38: ("Pink Sea Canal", "Pink Sea Canal", 1561),
    39: ("Grand Canal", "Grand Canal", 293),
    40: ("Blasterian Canal", "Blasterian Canal", 626),
    41: ("Antarctic Canal", "Antarctic Canal", 441),
    42: ("Northern Crabspian Canal", "Northern Crabpsian Canal", 93),
    43: ("Kattenburg Canal", "Kattenburg Canal", 567, (566, 567), 73, 52, 100, "lok_kattenburg_canal_being_built", "clr_global_flag = FISHY_PASS_CANAL_DISABLED", 29),
    44: ("Felindaltenkat Canal", "Felindaltenkat Canal", 553, (95, 98, 553), 146, 52, 150, "lok_felindaltenkat_canal_being_built", "clr_global_flag = EZIKATZEN_CANAL_DISABLED", 30),
}
NOTE = "Written by agent_tools/wonder_data.py. Edit the table there, not this file."
TOP_LEVEL = 6  # Highest level plus the capital bonus, checked against the constants.

# Order in the panel: Wonders, then crossings, both alphabetical. Accents do not count.
ORDER = {n: i for i, n in enumerate((n for group in (WONDERS, CROSSINGS) for n in sorted(group, key=lambda n: unicodedata.normalize("NFKD", group[n][0]).encode("ascii", "ignore").lower())), 1)}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def block(text, start):
    depth = 0
    for i in range(text.index("{", start), len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        if not depth:
            return text[start:i + 1]
    raise ValueError("unbalanced block")


def plain(value):
    return f"{value.normalize():f}"


def switch(cases, pad="\t"):
    out = ""
    for n, (number, lines) in enumerate(cases):
        out += f"{pad}{'else_if' if n else 'if'} = {{\n{pad}\tlimit = {{ check_variable = {{ lok_wonder = {number} }} }}\n"
        out += "".join(f"{pad}\t{line}\n" for line in lines) + f"{pad}}}\n"
    return out


def defined(name, cases, last=None):
    out = f"defined_text = {{\n\tname = {name}\n"
    for trigger, key in cases:
        out += f"\ttext = {{\n\t\ttrigger = {{ {trigger} }}\n\t\tlocalization_key = {key}\n\t}}\n"
    return out + (f"\ttext = {{\n\t\tlocalization_key = {last}\n\t}}\n" if last else "") + "}\n\n"


def build():
    constants = {k: int(v) for k, v in re.findall(r"^\t(\w+) = (-?\d+)$", read("common/script_constants/lok_wonder_constants.txt"), re.M)}
    assert TOP_LEVEL == constants["max_level"] + constants["capital_bonus"] and (min(CROSSINGS), max(CROSSINGS)) == (constants["first_crossing"], constants["last_crossing"])
    dynamic = read("common/dynamic_modifiers/LOK_dynamic_modifiers.txt")
    keys, texts, old = {}, {}, read("localisation/english/global/LOK_wonders_l_english.yml")
    for name, n in re.findall(r"(\w+) = wonder_modifiers_values\^(\d+)", block(dynamic, dynamic.index("\nlok_wonder_modifier = {"))):
        keys.setdefault(int(n), []).append(name)
    for n, text, style in re.findall(r'^ +wonder_modifiers_(\d+):\d* "(.*?): \[\?[^|\]]*\|([^\]]*)\]', old, re.M):
        texts[int(n)] = (text, re.sub(r"[\d=]", "", style))

    place = load = opened = reserve = free = shores = taken = ideas = ""
    loc = []
    cases = []
    for number, (title, state, level, bonuses) in WONDERS.items():
        assert 1 <= len(bonuses) <= 3, title
        if level is not None:
            place += f"\t{state} = {{ # {title}\n\t\tset_variable = {{ lok_wonder = {number} }}\n\t\tset_variable = {{ lok_wonder_level = {level} }}\n\t\tlok_wonder_register = yes\n\t}}\n"
        cases.append((number, [f"set_variable = {{ lok_wonder_order = {ORDER[number]} }}"] + [f"add_to_array = {{ array = lok_wonder_steps value = {plain(Decimal(s))} }}" for _, s in bonuses]))
        lines, tips = [], []
        for i, (what, step) in enumerate(bonuses):
            text, style = texts[what] if isinstance(what, int) else CUSTOM[what][:2]
            step = Decimal(step) * (100 if "%" in style else 1)
            digits = max(0, -step.normalize().as_tuple().exponent)
            lines.append(f"{text}: [?THIS.lok_wonder_now^{i}|{style}{digits}=]")
            tips.append(f"{text}: [?THIS.lok_wonder_steps^{i}|{style}{digits}=]")
        loc += [(f"lok_wonder_{number}", f"$var_wonder.{number}$", 0), (f"lok_wonder_{number}_effect", "\\n".join(lines), 1), (f"lok_wonder_{number}_steps", "\\n".join(["$lok_wonder_steps_title$", *tips]), 1)]
        if number in LANDMARKS:
            loc += [(f"landmark_lok_wonder_{number}", f"$lok_wonder_{number}$", 0), (f"landmark_lok_wonder_{number}_desc", f"$var_wonder_desc.{number}$", 0), (f"landmark_lok_wonder_{number}_plural", f"$lok_wonder_{number}$", 0)]
        for n in range(1, TOP_LEVEL + 1):
            loc.append((f"lok_wonder_{number}_level_{n}", f"$lok_wonder_{number}$", 0))
            blocks = {"modifier": ""}
            for what, step in bonuses:
                value = plain(Decimal(step) * n)
                if isinstance(what, int):
                    blocks["modifier"] += "".join(f"\t\t\t\t{key} = {value}\n" for key in keys[what])
                    continue
                _, _, group, key, field = CUSTOM[what]
                blocks[group] = blocks.get(group, "") + (f"\t\t\t\t{key} = {{\n\t\t\t\t\t{field} = {value}\n\t\t\t\t\tinstant = yes\n\t\t\t\t}}\n" if field else f"\t\t\t\t{key} = {value}\n")
            ideas += (f"\t\tlok_wonder_{number}_level_{n} = {{ # {title}\n\t\t\tallowed = {{ always = no }}\n\t\t\tallowed_civil_war = {{ always = yes }}\n\t\t\tremoval_cost = -1\n"
                      + "".join(f"\n\t\t\t{group} = {{\n{body}\t\t\t}}\n" for group, body in blocks.items() if body) + "\t\t}\n")
    opening = {n: c for n, c in CROSSINGS.items() if len(c) > 3}
    for number, (title, _, state, *_rest) in CROSSINGS.items():
        place += f"\t{state} = {{ # {title}\n\t\tset_variable = {{ lok_wonder = {number} }}\n\t\tset_variable = {{ lok_wonder_level = {0 if number in opening else 1} }}\n\t\tlok_wonder_register = yes\n\t}}\n"
        cases.append((number, [f"set_variable = {{ lok_wonder_order = {ORDER[number]} }}"]))
        if number in opening:
            cases[-1][1].extend([f"set_variable = {{ lok_wonder_open_cost = {CROSSINGS[number][4]} }}", f"set_variable = {{ lok_wonder_open_weeks = {CROSSINGS[number][5]} }}"])
        loc += [(f"lok_wonder_{number}", title, 1),
                (f"lok_wonder_{number}_effect", "$lok_wonder_canal_effect$" if "Canal" in title else "$lok_wonder_bridge_effect$", 0),
                (f"landmark_lok_wonder_{number}", f"$lok_wonder_{number}$", 0), (f"landmark_lok_wonder_{number}_desc", "", 0), (f"landmark_lok_wonder_{number}_plural", f"$lok_wonder_{number}$", 0)]
    for number, (_, _, _, needs, *_rest) in opening.items():
        loc.append((f"lok_wonder_{number}_needs", ", ".join(f"§Y[{s}.GetName]§!" for s in needs), 0))
    load = switch(cases)
    opened = switch([(n, ["ROOT = {", f"\t{c[8]}", f"\tadd_political_power = {c[6]}", f"\tnews_event = {{ id = LOK_news.{c[9]} }}", "}"]) for n, c in opening.items()])
    reserve = switch([(n, [f"set_global_flag = {c[7]}"]) for n, c in opening.items()])
    free = switch([(n, [f"clr_global_flag = {c[7]}"]) for n, c in opening.items()])
    for number, c in opening.items():
        shores += f"\t\tAND = {{ # {c[0]}\n\t\t\tcheck_variable = {{ lok_wonder = {number} }}\n" + "".join(f"\t\t\t{s} = {{ lok_wonder_shore_is_open = yes }}\n" for s in c[3]) + "\t\t}\n"
        taken += f"\t\tAND = {{ # {c[0]}\n\t\t\tcheck_variable = {{ lok_wonder = {number} }}\n\t\t\thas_global_flag = {c[7]}\n\t\t}}\n"

    place_model, clear_model, buildings = [], [], ""
    for number, province in LANDMARKS.items():
        name = f"landmark_lok_wonder_{number}"
        where = [f"add_building_construction = {{ type = {name} level = 1 instant_build = yes province = {province} }}"]
        gone = f"province = {province}"
        if number == 18:
            where = [line for state, at in STEELLOFT.items() for line in ("if = {", f"\tlimit = {{ state = {state} }}", "\t" + where[0].replace(str(province), str(at)), "}")]
            gone = "province = { all_provinces = yes }"
        place_model.append((number, where))
        clear_model.append((number, [f"set_building_level = {{ type = {name} level = 0 instant_build = yes {gone} }}"]))
        buildings += (f"\t{name} = {{ # {(WONDERS.get(number) or CROSSINGS[number])[0]}\n\t\tbase_cost = 20000\n\t\tdamage_factor = 0 # Strategic bombing cannot damage it\n\t\ticon_frame = 22\n\t\tvalue = 5\n"
                      f"\t\tis_buildable = no\n\t\trepair_speed_factor = @landmark_repair_speed_factor\n\t\tonly_display_if_exists = yes\n"
                      f"\t\tspecial_icon = GFX_lok_wonder_{number}_landmark\n\t\tneed_detection = no # Avoid an engine access violation when a fogged province containing a facility is selected\n"
                      "\t\tlevel_cap = {\n\t\t\tprovince_max = 1\n\t\t}\n\t}\n")
    old_buildings = read("common/buildings/01_landmark_buildings.txt")
    head, tail = old_buildings[:old_buildings.index("\t# Wonders:")], old_buildings[old_buildings.index("}\n\nspawn_points"):]
    buildings = f"{head}\t# Wonders: icons in the province view, without map models. From here to the end of the block: {NOTE}\n{buildings}{tail}"

    everything = [*WONDERS, *CROSSINGS]
    is_it = "check_variable = {{ lok_wonder = {} }}".format
    toast = "var:lok_toast_states^lok_toast_index = {{ check_variable = {{ lok_wonder = {} }} }}".format
    icons = [(f"{is_it(n)} check_variable = {{ lok_wonder_level > 0 }}", f"GFX_lok_wonder_{n}") for n in everything]
    icons += [(is_it(n), f"GFX_lok_wonder_{n}_{'grey' if n in opening else 'ruined'}") for n in [*WONDERS, *opening]]
    sprites = [f"{n}" for n in everything] + [f"{n}_ruined" for n in WONDERS] + [f"{n}_grey" for n in opening]
    effects = (f"# {NOTE}\n# Logic: lok_wonder_effects.txt.\n\n# Any scope, once at game start.\nlok_wonder_place_all = {{\n{place}}}\n\n"
               f"# STATE with lok_wonder. Place in the list, bonus per level, or cost in thousands of IC and fewest weeks of a crossing.\nlok_wonder_load_data = {{\n\tclear_array = lok_wonder_steps\n{load}}}\n\n"
               f"# STATE, ROOT = builder. Opens a finished crossing.\nlok_wonder_open_crossing = {{\n{opened}}}\n\n"
               f"# STATE. Keeps the AI decision away from a crossing that is being built here, and frees it again.\nlok_wonder_reserve_crossing = {{\n{reserve}}}\n\nlok_wonder_free_crossing = {{\n{free}}}\n\n"
               f"# STATE. The icon in the province view.\nlok_wonder_place_landmark = {{\n{switch(place_model)}}}\n\nlok_wonder_clear_landmark = {{\n{switch(clear_model)}}}\n")
    triggers = (f"# {NOTE}\n\n# STATE of a crossing, ROOT = builder: every state it needs is open to us.\nlok_wonder_has_all_shores = {{\n\tOR = {{\n{shores}\t}}\n}}\n\n"
                f"# STATE of a crossing: somebody builds it, here or by decision.\nlok_wonder_crossing_is_taken = {{\n\tOR = {{\n{taken}\t}}\n}}\n")
    names = (f"# {NOTE}\n# Scope: the state of the Wonder. The two for the corner popups use ROOT, the player.\n\n"
             + defined("GetLokWonderName", [(is_it(n), f"lok_wonder_{n}") for n in everything])
             + defined("GetLokWonderEffect", [(is_it(n), f"lok_wonder_{n}_effect") for n in everything])
             + defined("GetLokWonderSteps", [(is_it(n), f"lok_wonder_{n}_steps") for n in WONDERS], "lok_wonder_status_none")
             + defined("GetLokWonderDesc", [(is_it(n), f"var_wonder_desc.{n}") for n in WONDERS], "lok_wonder_status_none")
             + defined("GetLokWonderNeeds", [(is_it(n), f"lok_wonder_{n}_needs") for n in opening], "lok_wonder_needs_state")
             + defined("GetLokWonderIcon", icons)
             + defined("GetLokToastWonder", [(toast(n), f"lok_wonder_{n}") for n in everything])
             + defined("GetLokToastWonderIcon", [(toast(n), f"GFX_lok_wonder_{n}") for n in everything]))
    gfx = f"# {NOTE}\n# Textures: agent_tools/wonder_assets.py.\nspriteTypes = {{\n" + "".join(
        f'\tspriteType = {{\n\t\tname = "GFX_lok_wonder_{s}"\n\t\ttexturefile = "gfx/interface/wonders/panel/lok_wonder_{s}.png"\n\t}}\n' for s in sprites) + "".join(
        f'\tspriteType = {{\n\t\tname = "GFX_lok_wonder_{n}_landmark"\n\t\ttexturefile = "gfx/interface/wonders/panel/lok_wonder_{n}_landmark.png"\n\t\tnoOfFrames = 2\n\t}}\n' for n in LANDMARKS) + "}\n"
    yml = f"l_english:\n # {NOTE}\n" + "".join(f' {k}:0 "{v}"{" #!" if ai else ""}\n' for k, v, ai in loc)
    idea_file = f"# Hidden spirits of the Wonders, one for each effective level. {NOTE}\n# Added and removed by lok_wonder_refresh.\nideas = {{\n\thidden_ideas = {{\n{ideas}\t}}\n}}\n"
    return {"common/scripted_effects/lok_wonder_data_effects.txt": effects, "common/scripted_triggers/lok_wonder_data_triggers.txt": triggers,
            "common/scripted_localisation/lok_wonder_data_scripted_loc.txt": names.rstrip("\n") + "\n", "common/ideas/lok_wonder_level_ideas.txt": idea_file,
            "common/buildings/01_landmark_buildings.txt": buildings,
            "interface/LOK_ui_wonders_icons.gfx": gfx, "localisation/english/misc_and_generated/LOK_wonder_data_l_english.yml": "\ufeff" + yml}


def check_widths(yml):
    """Every bonus at the highest level must fit on one line. Needs the game's font."""
    font = Path("C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV/gfx/fonts/hoi_16mbs.fnt")
    if not font.exists():
        return
    advance = {int(a): int(b) for a, b in re.findall(r"char id=(\d+)\s.*?xadvance=(-?\d+)", font.read_text("utf-8", errors="replace"))}
    names = {}
    for folder in (font.parents[2] / "localisation/english", ROOT / "localisation/english", ROOT / "localisation/english/replace"):
        for path in folder.rglob("*.yml"):
            names.update(re.findall(r'^\s*([\w.]+):\d*\s*"(.*)"', path.read_text("utf-8-sig", errors="replace"), re.M))
    names.update(re.findall(r'^ ([\w.]+):\d* "(.*)"', yml, re.M))
    wide = []
    for number, (_, _, _, bonuses) in WONDERS.items():
        for line, (what, step) in zip(names[f"lok_wonder_{number}_effect"].split("\\n"), bonuses):
            for _ in range(4):
                line = re.sub(r"\$([\w.]+)\$", lambda m: names.get(m[1], m[0]), line)
            value = iter((Decimal(step) * TOP_LEVEL, Decimal(step)))

            def number_text(match):
                amount = next(value)
                text = f"{amount * 100:.0f}%" if "%" in match[1] else plain(amount)
                return "+" + text if amount > 0 and "=" in match[1] else text
            line = re.sub(r"£\w+", "WW", line)  # An icon
            line = re.sub("§.", "", re.sub(r"\[\?[^|]*\|([^\]]*)\]", number_text, line))
            if (width := sum(advance.get(ord(c), 8) for c in line)) > LINE_WIDTH:
                wide.append(f"{line} ({width})")
    if wide:
        sys.exit(f"Wider than {LINE_WIDTH} pixels: " + "; ".join(wide))


def main():
    stale = []
    check_widths(build()["localisation/english/misc_and_generated/LOK_wonder_data_l_english.yml"])
    for path, text in build().items():
        data = text.replace("\n", "\r\n").encode("utf-8")
        target = ROOT / path
        if "--write" in sys.argv:
            target.write_bytes(data)
        elif not target.exists() or target.read_bytes() != data:
            stale.append(path)
    if stale:
        sys.exit("Out of date, run wonder_data.py --write: " + ", ".join(stale))
    print(f"Wonder data OK: {len(WONDERS)} Wonders and {len(CROSSINGS)} crossings")


if __name__ == "__main__":
    main()
