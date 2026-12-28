"""Starting food balance of every country, from the mod files.

Usage: python agent_tools/food_audit.py [--all] [--save saved_food.json]
Consumption follows calculate_food_consumption_in_state: manpower / 100k times the
species factor, rounded per state. Production is base state food times infrastructure
and country food modifiers, before trade. All states count as connected to the capital, so
countries with cut-off states are slightly overestimated. Ideas and techs are read from history files.
"""
import argparse
import collections
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
INFRA_BONUS = 0.15  # vanilla NBuildings.INFRASTRUCTURE_RESOURCE_BONUS, not overridden
CONNECTED_BONUS = 0.2  # SUPPLY_ROUTE_RESOURCE_BONUS, assumes every state is linked to the capital
# Startup grant in LOK_on_actions.txt ("Food for Arivoejobiden"): population_k / 200
GRANT_TAGS = {"KTN", "SMP", "MUL", "PRC", "KAP", "LTR"}
SKIP = set("ZZZ MUN XEN MRI JSR JZF JVE JMG JLD JOS JGL JDN JNS JCR JML".split())


def read(path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    return re.sub(r"#[^\n]*", "", text)


def block(text, start):
    depth = 0
    for i in range(text.index("{", start), len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        if depth == 0:
            return text[start:i + 1]
    return text[start:]


def number(pattern, text, default=0.0):
    m = re.search(pattern, text)
    return float(m[1]) if m else default


def species_factors():
    mods = read(ROOT / "common/dynamic_modifiers/LOK_species_trait_dynamic_modifiers.txt")
    trig = read(ROOT / "common/scripted_triggers/lok_species_trait_scripted_triggers.txt")
    factors = collections.defaultdict(lambda: 1.0)
    for m in re.finditer(r"^lok_species_(\w+)_trait_modifier = ", mods, re.M):
        value = number(r"lok_species_food_consumption_factor = ([-\d.]+)", block(mods, m.start()))
        t = re.search(r"^has_%s_trait = " % m[1], trig, re.M)
        if value and t:
            for s in re.findall(r"species = (\d+)", block(trig, t.start())):
                factors[int(s)] += value
    return factors


def modifier_values(folder):
    """Food output bonus per idea or technology id."""
    out = {}
    for path in (ROOT / folder).glob("*.txt"):
        text = read(path)
        if "local_resources_f" not in text:
            continue
        for m in re.finditer(r"^\t{1,2}(\w+) = \{", text, re.M):
            body = block(text, m.start())
            if len(body) > 6000:
                continue
            v = sum(float(x) for x in re.findall(
                r"\b(?:local_resources_factor|local_resources_food_factor) = ([-\d.]+)", body))
            if v:
                out[m[1]] = v
    return out


def audit():
    factors, res = species_factors(), collections.defaultdict(lambda: collections.Counter())
    pop_by_species = collections.defaultdict(collections.Counter)
    for path in (ROOT / "history/states").glob("*.txt"):
        t = read(path)
        owner = re.search(r"\bowner\s*=\s*(\w{3})", t)
        if not owner or owner[1] in SKIP:
            continue
        tag, r = owner[1], res[owner[1]]
        pop_k = number(r"\bmanpower\s*=\s*([\d.]+)", t) / 1000
        food = number(r"\bfood\s*=\s*([\d.]+)", t)
        if tag in GRANT_TAGS:
            food += pop_k / 200
        infra = number(r"\binfrastructure\s*=\s*(\d+)", t)
        food += 10 * number(r"\bhydroponics_farm\s*=\s*(\d+)", t)
        species = int(number(r"variable\s*=\s*\{\s*species\s*=\s*(\d+)", t))
        eaten = round(pop_k / 100 * max(factors[species], 0))
        r["base"] += food
        r["prod"] += food * (1 + INFRA_BONUS * infra + CONNECTED_BONUS)
        r["cons"] += eaten
        r["plain"] += round(pop_k / 100)
        r["pop_m"] += pop_k / 1000
        r["states"] += 1
        pop_by_species[tag][species] += pop_k
    bonus = {**modifier_values("common/ideas"), **modifier_values("common/technologies")}
    for path in (ROOT / "history/countries").glob("*.txt"):
        tag = path.name[:3]
        if tag in res:
            words = set(re.findall(r"\w+", read(path)))
            res[tag]["bonus"] = sum(v for k, v in bonus.items() if k in words)
    return res, pop_by_species


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--all", action="store_true", help="include countries with enough food")
    ap.add_argument("--save", help="JSON of saved country_food_* variables to compare")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    res, species = audit()
    saved = json.load(open(args.save))["c"] if args.save else {}
    rows = []
    for tag, r in res.items():
        prod = r["prod"] * (1 + r["bonus"])
        pct = 100 * prod / r["cons"] if r["cons"] else 999
        rows.append((pct, tag, prod, r))
    for pct, tag, prod, r in sorted(rows, key=lambda x: x[:2]):
        if pct >= 100 and not args.all:
            continue
        main_sp = species[tag].most_common(1)[0][0]
        line = (f"{tag} {pct:4.0f}% prod {prod:6.0f} eat {r['cons']:6.0f} gap {prod - r['cons']:6.0f}"
                f" no-traits {r['plain']:5.0f} base {r['base']:5.0f} bonus {r['bonus']:.2f}"
                f" pop {r['pop_m']:6.1f}M species {main_sp}")
        s = saved.get(tag)
        if s:
            line += (f" | save prod {s.get('country_food_production', 0):.0f}"
                     f" imp {s.get('country_food_imports', 0):.0f}"
                     f" eat {s.get('country_food_consumption', 0):.0f}")
        print(line)


if __name__ == "__main__":
    main()
