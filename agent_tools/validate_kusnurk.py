"""Read-only regressions for Kusnurk's technocrat coup and North Akiba peace.

This checks script structure and references, not HOI4 engine behaviour. The
separate non-technocrat audit documents existing problems without asserting
that those branches are complete.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "legacy_of_kattail_painter/painter_data"))
from model import child, parse, read_text, scalar, walk


def load(relative: str):
    source = read_text(ROOT / relative)
    # The editor parser is permissive; check braces independently as well.
    plain = re.sub(r'"(?:\\.|[^"\\])*"|#[^\n]*', "", source)
    depth = 0
    for brace in re.findall(r"[{}]", plain):
        depth += 1 if brace == "{" else -1
        assert depth >= 0, (relative, "unexpected closing brace")
    assert depth == 0, (relative, "unbalanced braces")
    return source, parse(source)


def identified(source, nodes, identifier):
    return next(n for _, n in walk(nodes) if n.children
                and (n.key == "focus" or scalar(source, n.children, "is_triggered_only") == "yes")
                and scalar(source, n.children, "id") == identifier)


def values(source, nodes, key):
    return [source[n.value_start:n.end].strip('"')
            for _, n in walk(nodes) if n.key == key and n.children is None]


def check_audit_fixes() -> None:
    source, roots = load("common/national_focus/KUS.txt")
    for identifier in ("KUS_flusiobalkan_associates", "KUS_wrestle_the_solakean_strait",
                       "KUS_safeguard_solakea_from_tyranny"):
        focus = identified(source, roots, identifier)
        prerequisites = [n for n in focus.children if n.key == "prerequisite"]
        assert len(prerequisites) == 1
        assert set(values(source, prerequisites, "focus")) == {
            "KUS_true_union", "KUS_national_defence_protocols"}
    for identifier in ("KUS_we_can_learn_from_them", "KUS_unification_of_solakean_felines",
                       "KUS_dig_into_their_stockpiles", "KUS_their_arrays_will_serve_us"):
        focus = identified(source, roots, identifier)
        available = child(child(focus.children, "available").children, "custom_trigger_tooltip")
        assert scalar(source, available.children, "tooltip") == "KUS_nekaston_fully_annexed_tt"
        assert scalar(source, child(available.children, "NOT").children, "country_exists") == "NEK"
        ownership = child(child(available.children, "NEK").children, "all_core_state")
        assert scalar(source, ownership.children, "is_owned_by") == "ROOT"
        assert scalar(source, focus.children, "cancel_if_invalid") == "yes"
    board = identified(source, roots, "KUS_joint_technology_board")
    grant = next(n for _, n in walk([board]) if n.key == "every_country")
    assert scalar(source, grant.children, "KUS_join_flusiobalkan_research") == "yes"

    source, roots = load("common/scripted_effects/KUS_flusiobalkan_scripted_effects.txt")
    helper = child(roots, "KUS_join_flusiobalkan_research")
    branch = child(helper.children, "if")
    eligible = child(branch.children, "limit")
    assert scalar(source, child(eligible.children, "NOT").children,
                  "is_in_tech_sharing_group") == "flusiobalkan_research"
    assert set(values(source, [child(eligible.children, "OR")], "tag")) == {"KUS"}
    assert values(source, [eligible], "is_in_faction_with") == ["KUS"]
    assert scalar(source, branch.children, "add_to_tech_sharing_group") == "flusiobalkan_research"
    notice = child(child(branch.children, "if").children, "country_event")
    assert scalar(source, notice.children, "id") == "KUS_event.111"
    assert source.index("add_to_tech_sharing_group", helper.start) < notice.start
    sync = child(roots, "KUS_sync_flusiobalkan_integration")
    assert values(source, [sync], "KUS_join_flusiobalkan_research") == ["yes"]
    assert "KUS_joint_technology_board" in source[sync.start:sync.end]

    source, roots = load("common/on_actions/00_on_actions.txt")
    actions = child(roots, "on_actions")
    for hook, recipient in (("on_offer_join_faction", "FROM"), ("on_join_faction", "ROOT")):
        action = child(actions.children, hook)
        assert values(source, [action], "KUS_join_flusiobalkan_research") == ["yes"]
        assert any(n.key == recipient and n.children
                   and scalar(source, n.children, "KUS_join_flusiobalkan_research") == "yes"
                   for _, n in walk([action]))

    source, roots = load("events/KUS_events.txt")
    for identifier in ("KUS_event.50", "KUS_event.80"):
        acceptance = child(identified(source, roots, identifier).children, "option")
        host = child(acceptance.children, "KUS")
        assert scalar(source, host.children, "add_to_faction") == "ROOT"
        assert scalar(source, host.children, "KUS_sync_flusiobalkan_integration") == "yes"
    pressure = child(identified(source, roots, "KUS_event.80").children, "option")
    leaving = child(pressure.children, "if")
    assert scalar(source, leaving.children, "leave_faction") == "yes"
    assert leaving.start < child(pressure.children, "KUS").start
    refusal = next(n for n in identified(source, roots, "KUS_event.70").children
                   if n.key == "option" and scalar(source, n.children, "name") == "KUS_event.70.b")
    release = child(child(refusal.children, "KUS").children, "set_autonomy")
    assert scalar(source, release.children, "target") == "ROOT"
    assert scalar(source, release.children, "autonomy_state") == "autonomy_free"
    leaving = child(refusal.children, "if")
    assert scalar(source, leaving.children, "leave_faction") == "yes"
    notification = next(n for _, n in walk([refusal]) if n.key == "country_event")
    assert release.start < leaving.start < notification.start
    assert scalar(source, notification.children, "id") == "KUS_event.72"
    assert identified(source, roots, "KUS_event.111")

    source, roots = load("common/decisions/KUS_decisions.txt")
    ratio = float(scalar(source, roots, "@kus_integration_factory_ratio"))
    assert ratio == 1.5
    decision = next(n for _, n in walk(roots) if n.key == "KUS_propose_full_integration")
    for tooltip, variable, industry in (
            ("KUS_1_5x_civs_tt", "KUS_integration_required_civs", "civilian"),
            ("KUS_1_5x_mils_tt", "KUS_integration_required_mils", "military")):
        block = next(n for _, n in walk([decision]) if n.key == "custom_trigger_tooltip"
                     and scalar(source, n.children, "tooltip") == tooltip)
        hidden = child(block.children, "hidden_trigger")
        assert scalar(source, child(hidden.children, "set_temp_variable").children,
                      variable) == f"FROM.num_of_{industry}_factories"
        assert scalar(source, child(hidden.children, "multiply_temp_variable").children,
                      variable) == "@kus_integration_factory_ratio"
        comparison = child(hidden.children, "check_variable")
        assert scalar(source, comparison.children, "var") == f"num_of_{industry}_factories"
        assert scalar(source, comparison.children, "value") == variable
        assert scalar(source, comparison.children, "compare") == "greater_than_or_equals"
        # Check integer-factory boundary cases, including exact equality and odd totals.
        for own, target, expected in ((14, 10, False), (15, 10, True), (16, 10, True),
                                      (4, 3, False), (5, 3, True), (0, 0, True)):
            assert (own >= target * ratio) is expected

    source, roots = load("events/KUS_katzenursk_events.txt")
    guards = []
    capitals = []
    for _, n in walk(roots):
        if n.key == "if" and n.children and values(source, [n], "transfer_state_to"):
            if scalar(source, child(n.children, "limit").children, "is_owned_by") == "KUS":
                guards.append(n)
        if n.key in ("if", "else_if") and n.children and child(n.children, "set_capital"):
            capital = scalar(source, child(n.children, "set_capital").children, "state")
            assert scalar(source, child(n.children, "limit").children, "owns_state") == capital
            capitals.append(capital)
    assert len(guards) == 6
    assert Counter(capitals) == {"225": 3, "231": 3, "716": 3}

    source, roots = load("common/scripted_effects/LOK_scripted_effects.txt")
    marker = source.index("set_state_flag = KUS_nuked_state")
    assert "original_tag = KUS" in source[marker - 180:marker]
    assert any(n.key == "ROOT" and n.children
               and scalar(source, n.children, "original_tag") == "KUS"
               and scalar(source, n.children, "has_completed_focus") == "KUS_mandate_bilingualism"
               for _, n in walk(roots))
    print("Audit fix checks passed: F-1/F-3, K-1/K-2/K-3, F-4 boundaries, F-5/F-6.")


def main() -> None:
    focus_source, focus_roots = load("common/national_focus/KUS.txt")
    tree = child(focus_roots, "focus_tree")
    focuses = [n for n in tree.children if n.key == "focus"]
    ids = [scalar(focus_source, n.children, "id") for n in focuses]
    assert len(ids) == len(set(ids))
    start = ids.index("KUS_subdue_jarvalin")
    end = ids.index("KUS_mandate_bilingualism")
    for focus in focuses[start:end]:
        assert values(focus_source, [child(focus.children, "available")],
                      "has_government") == ["authoritarian_democratic"]
    assert "ideology = technoautocracy" not in focus_source

    for identifier in ("KUS_second_leap", "KUS_construct_computronium_factories"):
        focus = identified(focus_source, focuses, identifier)
        reward = child(focus.children, "completion_reward")
        guarded = child(reward.children, "if")
        limit = child(guarded.children, "limit")
        assert scalar(focus_source, limit.children, "owns_state") == "225"
        assert scalar(focus_source, limit.children, "controls_state") == "225"
        assert child(guarded.children, "225")
        fallback = child(child(reward.children, "else").children,
                         "random_owned_controlled_state")
        assert scalar(focus_source, child(fallback.children, "limit").children,
                      "is_core_of") == "ROOT"

    event_source, event_roots = load("events/KUS_events.txt")
    coup = identified(event_source, event_roots, "KUS_event.24")
    assert values(event_source, [coup], "ruling_party") == ["authoritarian_democratic"]
    assert values(event_source, [coup], "ideology") == ["authoritarian_democratic"]
    assert values(event_source, [coup], "promote_character") == ["KUS_Konstantin_Roko"]
    propaganda = identified(event_source, event_roots, "KUS_event.22")
    assert values(event_source, [propaganda], "ideology") == ["authoritarian_democratic"]
    assert "ideology = technoautocracy" not in event_source
    assert "ruling_party = gestalt" in event_source
    idea_source, idea_roots = load("common/ideas/lok_KUS_ideas.txt")
    idea = next(n for _, n in walk(idea_roots) if n.key == "KUS_technocrat_propaganda")
    modifier = child(idea.children, "modifier")
    assert scalar(idea_source, modifier.children, "authoritarian_democratic_drift") == "0.10"
    assert child(modifier.children, "fascism_drift") is None
    assert not values(idea_source, [modifier], "neutrality_drift")

    war_source, war_roots = load("common/decisions/KUS_NEK_war_decisions.txt")
    decision = next(n for _, n in walk(war_roots) if n.key == "NEK_kusnurk_peace")
    required = child(decision.children, "available")
    assert {n.key for n in required.children} == {"225", "229"}
    for state in required.children:
        assert scalar(war_source, state.children, "is_controlled_by") == "NEK"
    peace_source, peace_roots = load("events/LOK_journal_events.txt")
    peace = identified(peace_source, peace_roots, "LOK_NEK.1")
    trigger = child(peace.children, "trigger")
    for state in ("225", "229"):
        assert scalar(peace_source, child(trigger.children, state).children,
                      "is_controlled_by") == "NEK"
    option = child(peace.children, "option")
    preview = child(child(decision.children, "remove_effect").children, "effect_tooltip")
    for source, block in ((peace_source, option), (war_source, preview)):
        for state in ("225", "229"):
            assert scalar(source, child(block.children, state).children,
                          "transfer_state_to") == "NEK"
        dmz = {n.key for n in block.children if n.children
               and scalar(source, n.children, "set_demilitarized_zone") == "yes"}
        assert dmz == {"715", "218", "231"}, dmz
    for state in ("225", "229"):
        ceded = child(option.children, state)
        assert scalar(peace_source, ceded.children, "set_state_flag") == "compliance_60_@NEK"

    source, roots = load("common/decisions/KUS_decisions.txt")
    mining = [n for _, n in walk(roots) if n.children
              and child(n.children, "available")
              and any(x.key == "225" and x.children for _, x in walk([n]))]
    assert len(mining) == 7
    for decision in mining:
        available = child(decision.children, "available")
        for key in ("owns_state", "controls_state"):
            assert scalar(source, available.children, key) == "225"
            assert values(source, [child(decision.children, "cancel_trigger")], key) == ["225"]
    for identifier in ("KUS_crush_rebels", "KUS_reform_katzen_culture"):
        decision = next(n for _, n in walk(roots) if n.key == identifier)
        target = child(child(decision.children, "target_trigger").children, "FROM")
        for key in ("is_owned_by", "is_controlled_by"):
            assert scalar(source, target.children, key) == "ROOT"
            assert values(source, [child(decision.children, "cancel_trigger")], key) == ["ROOT"]

    for size in ("", "medium", "small"):
        directory = ROOT / "gfx/flags" / size
        source = directory / "KUS_neutrality.tga"
        target = directory / "KUS_authoritarian_democratic.tga"
        assert source.read_bytes() != target.read_bytes()
        with Image.open(source) as original, Image.open(target) as copied:
            assert (original.size, original.mode) == (copied.size, copied.mode)

    # KUS-specific leader types move; the global authdem technocracy type does not.
    character_source, character_roots = load("common/characters/KUS.txt")
    characters = child(character_roots, "characters")
    roko = child(characters.children, "KUS_Konstantin_Roko")
    assert scalar(character_source, child(roko.children, "country_leader").children,
                  "ideology") == "technocracy"
    ideology_source, ideology_roots = load("common/ideologies/00_ideologies.txt")
    ideologies = child(ideology_roots, "ideologies")
    neutrality = child(ideologies.children, "neutrality")
    assert child(child(neutrality.children, "types").children, "technoautocracy")
    authdem = child(ideologies.children, "authoritarian_democratic")
    assert child(child(authdem.children, "types").children, "technocracy")
    provisional = identified(focus_source, focus_roots, "KUS_the_final_touches")
    assert values(focus_source, [provisional], "ideology") == ["technocracy"]
    restored = identified(event_source, event_roots, "KUS_event.42")
    assert values(event_source, [restored], "ideology") == ["technocracy"]
    assert values(event_source, [coup], "drop_cosmetic_tag") == ["yes"]
    nationalist_source, nationalist_roots = load("events/KUS_katzenursk_events.txt")
    nationalists = identified(nationalist_source, nationalist_roots, "KUS_katzenursk.3")
    assert values(nationalist_source, [nationalists], "ruling_party") == [
        "social_conservative", "social_conservative"]

    def localisation(relative):
        data = (ROOT / "localisation/english" / relative).read_bytes()
        assert data.startswith(b"\xef\xbb\xbfl_english:\r\n")
        return dict(re.findall(r'^\s*([^\s:#]+):\d*\s*"(.*)"',
                               data.decode("utf-8-sig"), re.M))

    countries = localisation("national_attributes/LOK_countries_l_english.yml")
    parties = localisation("national_attributes/LOK_parties_l_english.yml")
    kus = localisation("countries/KUS_l_english.yml") | parties | localisation("national_attributes/LOK_character_traits_l_english.yml")
    assert countries["KUS_authoritarian_democratic"] == "Estalai Technocratic State"
    assert countries["KUS_authoritarian_democratic_DEF"] == "the Estalai Technocratic State"
    for suffix in ("", "_DEF"):
        assert countries["KUS_social_conservative" + suffix] == countries[
            "KUS_UNITARY_STATE_social_conservative" + suffix]
    for suffix, key in (("_party", "KUS_unitary_nationalists"),
                        ("_party_long", "KUS_unitary_nationalists_long")):
        assert parties["KUS_social_conservative" + suffix] == kus[key]
    assert parties["KUS_authoritarian_democratic_party"] == "UDR - Technocrats"
    assert parties["KUS_authoritarian_democratic_party_long"] == "Union for Democratic Renewal - Technocrats"

    assert countries["KUS_neutrality"] == "Kingdom of Kusnurk"
    assert countries["KUS_neutrality_DEF"] == "the Kingdom of Kusnurk"
    assert parties["KUS_neutrality_party"] == "$neutrality$"
    assert parties["KUS_neutrality_party_long"] == "$neutrality$"
    assert "KUS_UNITARY_STATE_authoritarian_democratic" not in countries
    basilisk = child(characters.children, "KUS_Rokos_Basilisk")
    assert scalar(character_source, child(basilisk.children, "country_leader").children,
                  "ideology") == "technocracy"
    conservative = child(ideologies.children, "social_conservative")
    assert child(child(conservative.children, "types").children, "conservatism")
    assert values(nationalist_source, [nationalists], "ideology") == [
        "social_conservative", "conservatism", "conservatism"]
    populations = [n for _, n in walk(nationalist_roots) if n.key == "set_popularities"]
    assert len(populations) == 5
    for population in populations:
        keys = [n.key for n in population.children]
        assert len(keys) == len(set(keys))
        assert "authoritarian_democratic" not in keys
        assert sum(int(nationalist_source[n.value_start:n.end]) for n in population.children) == 100
    jon = next(n for n in populations if scalar(nationalist_source, n.children, "social_liberal") == "55")
    assert scalar(nationalist_source, jon.children, "social_conservative") == "30"
    unitary = [n for n in focuses if child(n.children, "available")
               and "KUS_unitary_state_path" in values(focus_source,
                   child(n.children, "available").children, "has_country_flag")
               and any(x.key == "has_country_flag" and
                       focus_source[x.value_start:x.end] == "KUS_unitary_state_path"
                       for x in child(n.children, "available").children)]
    assert len(unitary) == 21
    for focus in unitary:
        assert scalar(focus_source, child(focus.children, "available").children,
                      "has_government") == "social_conservative"
    dynamic_source, dynamic_roots = load("common/dynamic_modifiers/KUS_dynamic_modifiers.txt")
    unity = child(dynamic_roots, "KUS_one_people_one_government")
    assert scalar(dynamic_source, unity.children, "social_conservative_drift") == "KUS_opop_drift"
    assert not values(dynamic_source, [unity], "authoritarian_democratic_drift")
    assert "$social_conservative_drift$" in kus["KUS_one_people_one_government_add_tt"]
    assert "§nNationalists§!" in kus["KUS_proclaim_new_kusnurk_tt"]
    decisions_source, decisions_roots = load("common/decisions/KUS_nationalist_decisions.txt")
    category = child(decisions_roots, "KUS_nationalist_decisions")
    assert len(category.children) == 3
    for decision in category.children:
        assert scalar(decisions_source, child(decision.children, "available").children,
                      "has_government") == "social_conservative"
        cancel = child(child(decision.children, "cancel_trigger").children, "OR")
        assert scalar(decisions_source, child(cancel.children, "NOT").children,
                      "has_government") == "social_conservative"
    category_source, category_roots = load("common/decisions/categories/lok_general_decision_categories.txt")
    category = child(category_roots, "KUS_nationalist_decisions")
    assert scalar(category_source, child(category.children, "visible").children,
                  "has_government") == "social_conservative"
    for size in ("", "medium", "small"):
        directory = ROOT / "gfx/flags" / size
        art = [(directory / f"KUS_{ideology}.tga").read_bytes() for ideology in
               ("social_conservative", "authoritarian_democratic", "neutrality")]
        assert len(set(art)) == 3

    for relative in ("countries/KUS_l_english.yml", "global/LOK_journal_entries_l_english.yml",
                     "global/LOK_news_l_english.yml", "national_attributes/LOK_parties_l_english.yml", "national_attributes/LOK_countries_l_english.yml"):
        data = (ROOT / "localisation/english" / relative).read_bytes()
        assert data.startswith(b"\xef\xbb\xbfl_english:\r\n")
        keys = re.findall(r'^\s*([^\s:#]+):\d*\s*"', data.decode("utf-8-sig"), re.M)
        assert not [k for k, count in Counter(keys).items() if count > 1]
    print(f"Kusnurk checks passed: {end - start} authdem focuses, coup/propaganda, "
          "peace requirements/preview/effects, 7 mining and 2 state decisions, "
          "distinct ideology flags, localisation BOM/headers/unique keys, script braces.")
    check_audit_fixes()


if __name__ == "__main__":
    main()
